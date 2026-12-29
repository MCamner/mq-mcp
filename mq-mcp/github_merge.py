"""SHA-conditional GitHub merge, gated by mq-agent's private approval broker.

No auto-merge, admin bypass, force push or retry of a recorded write attempt.
GitHub data is untrusted; only bounded identifiers and fingerprints cross IPC.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import selectors
import subprocess
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Iterator

_REPO = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$')
_ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$')
_SHA = re.compile(r'^[0-9a-f]{40}$')


def instant(value: str) -> datetime:
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('naive timestamp')
    return result


def revision(value: str) -> str:
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError('invalid revision')
    return value


class GitHub:
    def request(self, endpoint: str, payload: dict | None = None):
        argv = ['gh', 'api', '--hostname', 'github.com', '-H', 'Accept: application/vnd.github+json']
        if payload is not None:
            argv += ['--method', 'PUT', '--input', '-']
        result = subprocess.run(argv + [endpoint], input=json.dumps(payload) if payload else None,
                                capture_output=True, text=True, timeout=30, check=False)
        if result.returncode:
            raise ValueError('GitHub unavailable or refused request')
        return json.loads(result.stdout)

    def get(self, endpoint: str):
        return self.request(endpoint)

    def merge(self, repo: str, pr: int, sha: str):
        return self.request(f'repos/{repo}/pulls/{pr}/merge',
                            {'sha': sha, 'merge_method': 'squash'})


class ApprovalBroker:
    """Only a fixed mq-agent command, never arguments supplied by repo content."""
    def command(self, *args: str) -> list[str]:
        return ['mq-agent', 'follow-up', 'continuation', 'broker', *args]

    def call(self, *args: str) -> dict:
        result = subprocess.run(self.command(*args), capture_output=True, text=True,
                                timeout=15, check=False)
        if result.returncode:
            raise ValueError('approval authority refused or unavailable')
        return json.loads(result.stdout)

    def show(self, approval_id: str) -> dict:
        return self.call('show', approval_id)

    def receipt(self, approval_id: str, sha: str) -> None:
        self.call('receipt', approval_id, '--merge-sha', sha)

    @contextmanager
    def transaction(self, approval_id: str, operator: str, policy: str) -> Iterator[dict]:
        proc = subprocess.Popen(self.command('transaction', approval_id, '--operator', operator,
                                            '--policy', policy), stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            assert proc.stdout is not None and proc.stdin is not None
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                if not selector.select(timeout=15):
                    raise ValueError('approval authority timeout')
                line = proc.stdout.readline(8192)
            if not line:
                raise ValueError('approval authority refused')
            record = json.loads(line)
            yield record
        finally:
            if proc.stdin:
                proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            if proc.stdout:
                proc.stdout.close()


class MergeExecutor:
    def __init__(self, *, gh=None, broker=None, clock=None):
        self.gh = gh or GitHub()
        self.broker = broker or ApprovalBroker()
        self.clock = clock or (lambda: datetime.now(UTC))

    def preflight(self, repo: str, pull_request: int) -> dict:
        if not _REPO.fullmatch(repo) or type(pull_request) is not int or pull_request < 1:
            raise ValueError('invalid target')
        operator = self.gh.get('user')['login']
        pr = self.gh.get(f'repos/{repo}/pulls/{pull_request}')
        head = revision(pr['head']['sha'])
        if pr['base']['ref'] != 'main':
            raise ValueError('only main is supported')
        branch = self.gh.get(f'repos/{repo}/branches/main')
        if 'protection' not in branch:
            raise ValueError('branch protection is unknown')
        base_sha = revision(branch['commit']['sha'])
        rules = self.gh.get(f'repos/{repo}/rules/branches/main')
        if not isinstance(rules, list):
            raise ValueError('rules are unknown')
        policy = hashlib.sha256(json.dumps(
            {'protection': branch['protection'], 'rules': rules, 'base_sha': base_sha},
            sort_keys=True, separators=(',', ':'),
        ).encode()).hexdigest()
        required: dict[str, set[int]] = {}
        protection = branch['protection'] or {}
        classic = protection.get('required_status_checks') or {}
        if protection.get('enabled') and classic.get('enforcement_level', 'everyone') != 'off':
            for check in classic.get('checks') or []:
                required.setdefault(check['context'], set()).add(check.get('app_id') or 0)
        for rule in rules:
            if rule.get('type') == 'required_status_checks':
                for check in (rule.get('parameters') or {}).get('required_status_checks') or []:
                    required.setdefault(check['context'], set()).add(check.get('integration_id') or 0)
        ready = bool(required) and len(required) <= 100
        listing = self.gh.get(f'repos/{repo}/commits/{head}/check-runs?per_page=100&filter=latest')
        runs = listing.get('check_runs') or []
        ready = ready and int(listing.get('total_count', len(runs))) == len(runs)
        now = self.clock()
        for name, pins in required.items():
            pinned = pins - {0}
            if len(pinned) > 1:
                ready = False
            matches = [r for r in runs if r.get('name') == name and
                       (not pinned or (r.get('app') or {}).get('id') in pinned)]
            if len(matches) != 1:
                ready = False
                continue
            check = matches[0]
            completed = instant(check['completed_at']) if check.get('completed_at') else None
            ready = ready and (
                check.get('head_sha') == head and check.get('status') == 'completed'
                and check.get('conclusion') == 'success' and completed is not None
                and now - timedelta(days=1) <= completed <= now
            )
        ready = bool(ready and pr.get('state') == 'open' and not pr.get('merged')
                     and pr.get('draft') is False and pr.get('mergeable') is True
                     and pr.get('mergeable_state') == 'clean')
        return {'schema': 'mq.pr-merge-preflight.v1', 'repo': repo, 'pull_request': pull_request,
                'operator': operator, 'head_sha': head, 'base': 'main', 'base_sha': base_sha,
                'policy': policy, 'ready': ready}

    def _matching(self, record: dict, snapshot: dict) -> bool:
        keys = ('repo', 'pull_request', 'operator', 'head_sha', 'base', 'base_sha', 'policy')
        now = self.clock()
        return (all(record.get(k) == snapshot.get(k) for k in keys)
                and instant(record['created_at']) <= now < instant(record['expires_at']))

    def _reconcile(self, approval_id: str, record: dict) -> dict:
        repo, number = record['repo'], record['pull_request']
        if not _REPO.fullmatch(repo) or type(number) is not int or number < 1:
            raise ValueError('invalid authority target')
        pr = self.gh.get(f'repos/{repo}/pulls/{number}')
        if (pr['head']['sha'] != record['head_sha'] or pr['base']['ref'] != record['base']):
            return {'status': 'denied', 'reason': 'target_changed'}
        if not pr.get('merged'):
            return {'status': 'uncertain', 'reason': 'attempt_recorded_no_retry'}
        merge_sha = revision(pr['merge_commit_sha'])
        if record.get('merge_sha') and merge_sha != record['merge_sha']:
            return {'status': 'denied', 'reason': 'receipt_conflict'}
        self.broker.receipt(approval_id, merge_sha)
        return {'status': 'merged', 'merge_sha': merge_sha, 'main_verified': False}

    def execute(self, approval_id: str) -> dict:
        if os.environ.get('MQ_MCP_ALLOW_GITHUB_MERGE') != '1':
            return {'status': 'denied', 'reason': 'server_disabled'}
        if not _ID.fullmatch(approval_id):
            return {'status': 'denied', 'reason': 'invalid_approval_id'}
        attempted = False
        try:
            record = self.broker.show(approval_id)
            if record.get('state') in {'attempted', 'merged'}:
                return self._reconcile(approval_id, record)
            if record.get('state') != 'approved':
                return {'status': 'denied', 'reason': 'not_approved'}
            snapshot = self.preflight(record['repo'], record['pull_request'])
            if not self._matching(record, snapshot):
                return {'status': 'denied', 'reason': 'approval_context_changed'}
            if not snapshot['ready']:
                return {'status': 'waiting', 'reason': 'checks_or_branch_not_ready'}
            with self.broker.transaction(approval_id, snapshot['operator'], snapshot['policy']) as grant:
                attempted = True
                current = self.preflight(record['repo'], record['pull_request'])
                if not self._matching(grant, current) or not current['ready']:
                    return {'status': 'denied', 'reason': 'preconditions_changed'}
                # GitHub compares this SHA at the write boundary, not when
                # auto-merge is enabled. No bypass or auto-merge option exists.
                self.gh.merge(record['repo'], record['pull_request'], record['head_sha'])
            # Never trust a PUT receipt alone: observe the actual external effect.
            return self._reconcile(approval_id, record)
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, TimeoutError):
            return {'status': 'uncertain' if attempted else 'denied',
                    'reason': 'reconcile_required' if attempted else 'authority_or_provider_unavailable'}
