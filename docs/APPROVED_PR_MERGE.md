# Approved PR merge execution boundary

`github_merge_preflight(repo, pull_request)` (Class B) reads GitHub.com identity,
PR/head, main revision, branch protection/rules and required check runs. It
returns `mq.pr-merge-preflight.v1` with an immutable target and policy fingerprint.
It creates no approval and writes nothing.

`github_merge_approved(approval_id)` (Class D) is disabled unless the server was
started with `MQ_MCP_ALLOW_GITHUB_MERGE=1`. It takes **only** an approval id;
repo, head and policy cannot be overridden by tool arguments or model text.
It requires the matching mq-agent `follow-up continuation broker` executable
and the same private approval root, OS user and GitHub.com identity.

mq-agent owns approval creation, expiry, revocation, per-approval locking and
durable intent/results. mq-mcp owns fresh GitHub preconditions and exactly one
SHA-conditional squash-merge request. An attempt is durably recorded and the
broker lock held across the request. Expiry and all target/policy conditions
are rechecked immediately before PUT. Unknown/failed/skipped/ambiguous/stale CI
or a PR whose mergeable state is not `clean` cannot authorize a merge.

A recorded attempt is never dispatched again. After a timeout or crash the
same tool only GETs the PR and reconciles the actual effect. An attempt that
crashed before sending the request may require a new explicit approval after
operator inspection. The API has an atomic head condition, but no atomic local
policy/base-fingerprint condition; GitHub enforces branch rules at merge time.
There is no auto-merge, admin bypass, force push, branch deletion or generic
write entrypoint. The tool is forbidden in ordinary workflow plans.

Successful merge returns `status=merged`, `merge_sha` and `main_verified=false`.
mq-agent separately verifies required checks on the exact current main revision.
A merge receipt cannot stand in for that verification.

Install matching mq-agent before mq-mcp, then explicitly enable the flag and
restart the server. An old/missing broker fails closed. Keep the executable
PATH and `MQ_PR_CONTINUATION_ROOT` in the trusted service environment. Neither
installation nor enabling the live service is performed by tests.
See mq-agent's `docs/PR_CONTINUATION.md` for approve/show/revoke/execute commands,
trust boundaries, bounded waiting, recovery and rollback.

Tests use fabricated GitHub data. To exercise the real broker without network:

```sh
cd ../mq-agent
MQ_MCP_TEST_ROOT=../mq-mcp python -m pytest tests/test_pr_continuation_integration.py -q
```
