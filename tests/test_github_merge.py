"""GitHub execution boundary; all effects are fabricated."""
import sys
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mq-mcp'))
from github_merge import MergeExecutor

NOW = datetime(2026, 12, 29, tzinfo=UTC)
HEAD, BASE, MERGE = 'a' * 40, 'b' * 40, 'c' * 40


class Gh:
    def __init__(self):
        self.writes = []
        self.pr = {'head': {'sha': HEAD}, 'base': {'ref': 'main'}, 'state': 'open',
                   'merged': False, 'draft': False, 'mergeable': True, 'mergeable_state': 'clean'}
        self.rules = [{'type': 'required_status_checks', 'parameters': {
            'required_status_checks': [{'context': 'test', 'integration_id': 7}]}}]
        self.checks = [{'name': 'test', 'head_sha': HEAD, 'app': {'id': 7},
                        'status': 'completed', 'conclusion': 'success',
                        'completed_at': NOW.isoformat()}]
        self.lost_reply = False

    def get(self, endpoint):
        if endpoint == 'user':
            return {'login': 'operator'}
        if '/pulls/' in endpoint:
            return dict(self.pr)
        if '/rules/branches/' in endpoint:
            return self.rules
        if '/branches/' in endpoint:
            return {'commit': {'sha': BASE}, 'protection': {}}
        return {'total_count': len(self.checks), 'check_runs': self.checks}

    def merge(self, repo, pr, sha):
        self.writes.append((repo, pr, sha))
        self.pr.update(merged=True, state='closed', merge_commit_sha=MERGE)
        if self.lost_reply:
            raise TimeoutError('reply lost')
        return {'merged': True, 'sha': MERGE}


class Broker:
    def __init__(self, executor):
        snapshot = executor.preflight('owner/repo', 7)
        self.record = dict(snapshot, approval_id='merge-1', state='approved',
                           created_at=NOW.isoformat(), expires_at=(NOW + timedelta(hours=1)).isoformat())
        self.claims = 0
        self.before_claim = lambda: None

    def show(self, approval_id):
        return dict(self.record)

    @contextmanager
    def transaction(self, approval_id, operator, policy):
        self.before_claim()
        if self.record['state'] != 'approved':
            raise ValueError('not approved')
        self.claims += 1
        self.record['state'] = 'attempted'
        yield self.record

    def receipt(self, approval_id, sha):
        self.record.update(state='merged', merge_sha=sha)


@pytest.fixture
def world(monkeypatch):
    monkeypatch.setenv('MQ_MCP_ALLOW_GITHUB_MERGE', '1')
    gh = Gh()
    executor = MergeExecutor(gh=gh, clock=lambda: NOW)
    broker = Broker(executor)
    executor.broker = broker
    return executor, gh, broker


def test_exact_merge_and_readonly_reconciliation(world):
    executor, gh, broker = world
    result = executor.execute('merge-1')
    assert result['status'] == 'merged' and result['merge_sha'] == MERGE
    assert gh.writes == [('owner/repo', 7, HEAD)]
    assert executor.execute('merge-1')['status'] == 'merged'
    assert len(gh.writes) == broker.claims == 1


@pytest.mark.parametrize('change', ['head', 'base', 'policy', 'operator', 'expired', 'revoked', 'clock'])
def test_changed_approval_context_never_writes(world, change):
    executor, gh, broker = world
    if change == 'head':
        gh.pr['head']['sha'] = 'd' * 40
    elif change == 'base':
        gh.pr['base']['ref'] = 'other'
    elif change == 'policy':
        gh.rules.append({'type': 'pull_request'})
    elif change == 'operator':
        broker.record['operator'] = 'someone-else'
    elif change == 'expired':
        broker.record['expires_at'] = NOW.isoformat()
    elif change == 'revoked':
        broker.record['state'] = 'revoked'
    else:
        broker.record['created_at'] = (NOW + timedelta(seconds=1)).isoformat()
    assert executor.execute('merge-1')['status'] == 'denied'
    assert gh.writes == [] and broker.claims == 0


@pytest.mark.parametrize('change', ['pending', 'failed', 'skipped', 'missing', 'wrong_app',
                                   'stale', 'future', 'ambiguous', 'blocked', 'unknown_policy'])
def test_required_checks_and_branch_protection_fail_closed(world, change):
    executor, gh, broker = world
    if change in {'pending', 'failed', 'skipped'}:
        gh.checks[0]['conclusion'] = {'pending': None, 'failed': 'failure', 'skipped': 'skipped'}[change]
    elif change == 'missing':
        gh.checks = []
    elif change == 'wrong_app':
        gh.checks[0]['app']['id'] = 8
    elif change == 'stale':
        gh.checks[0]['completed_at'] = (NOW - timedelta(days=2)).isoformat()
    elif change == 'future':
        gh.checks[0]['completed_at'] = (NOW + timedelta(seconds=1)).isoformat()
    elif change == 'ambiguous':
        gh.checks *= 2
    elif change == 'blocked':
        gh.pr['mergeable_state'] = 'blocked'
    else:
        gh.rules = []
    assert executor.execute('merge-1')['status'] in {'waiting', 'denied'}
    assert gh.writes == [] and broker.claims == 0


def test_rechecks_preconditions_after_authorization(world):
    executor, gh, broker = world
    broker.before_claim = lambda: gh.pr.update(mergeable_state='blocked')
    assert executor.execute('merge-1')['status'] == 'denied'
    assert gh.writes == []


def test_lost_reply_and_crash_before_write_never_repeat_write(world):
    executor, gh, broker = world
    gh.lost_reply = True
    assert executor.execute('merge-1')['status'] == 'uncertain'
    assert executor.execute('merge-1')['status'] == 'merged'
    assert len(gh.writes) == 1
    broker.record['state'] = 'attempted'
    gh.pr.update(merged=False, state='open')
    assert executor.execute('merge-1')['status'] == 'uncertain'
    assert len(gh.writes) == 1


def test_server_disabled_never_reads_or_writes(world, monkeypatch):
    executor, gh, broker = world
    monkeypatch.delenv('MQ_MCP_ALLOW_GITHUB_MERGE')
    assert executor.execute('merge-1')['status'] == 'denied'
    assert gh.writes == [] and broker.claims == 0


def test_merge_tools_are_not_retryable_workflow_writes():
    import tool_policy
    policy = tool_policy.get_policy('github_merge_approved')
    assert policy['network'] and policy['write']
    assert policy['approval'] == 'forbidden'
    assert policy['workflow_allowed'] is False
    assert policy['retry_safe'] is False


def test_github_merge_uses_only_conditional_put(monkeypatch):
    import json
    import subprocess
    from github_merge import GitHub
    calls = []
    def run(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, json.dumps({'merged': True, 'sha': MERGE}), '')
    monkeypatch.setattr(subprocess, 'run', run)
    GitHub().merge('owner/repo', 7, HEAD)
    argv, options = calls[0]
    assert argv == ['gh', 'api', '--hostname', 'github.com', '-H',
                    'Accept: application/vnd.github+json', '--method', 'PUT', '--input', '-',
                    'repos/owner/repo/pulls/7/merge']
    assert json.loads(options['input']) == {'sha': HEAD, 'merge_method': 'squash'}
    assert options['timeout'] == 30
