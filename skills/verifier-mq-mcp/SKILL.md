---
name: verifier-mq-mcp
description: Verify that an mq-mcp tool or HTTP route really does what it should, such as returning a value, writing a file or refusing a path, by calling it on a private server started from this checkout. Use for "verify that tool X works", "verify that it refuses paths outside the repo", or to see whether the running service has a change loaded. Reading the source or calling the function directly does not count. Not for safety classification or release gates.
---

# Verify mq-mcp changes

Start the code in this checkout, call what changed and read the answer. The
running service on port 8765 is not the code under test.

Do not import `server.py` or run functions taken out of it. That skips argument
validation, registration and the transport, which is where a tool can fail. If
the server cannot be started, report BLOCKED with the error.

Report only. Fix a fault only when the task includes fixing.

## When to use

* A tool, resolver or HTTP route in `mq-mcp/server.py` has changed
* The question is whether the running service has a change loaded

## When not to use

* Tool safety classes and contracts — use `mcp-tool-safety-maintainer`
* Bridget and `bridge.py` — use `bridget-bridge-maintainer`
* Release gates — use `release-readiness`

## Evals

### Should trigger

* "verify that the new tool works"
* "does the path resolver really block this?"
* "is my change live in the running server?"

### Should not trigger

* "run the tests" → the commands under Tests And Gates in `AGENTS.md`
* "which class should this tool have?" → use `mcp-tool-safety-maintainer`

## 1. Find the change

```bash
git status -sb
git diff origin/main --stat
```

The diff decides what to call. If it holds only docs or tests, report SKIP.

## 2. Look up the tool before calling it

```bash
python3 - <tool> <<'PY'
import json, sys
tools = json.load(open("docs/tool_contracts.json"))["tools"]
print(json.dumps([t for t in tools if t["name"] == sys.argv[1]], indent=2))
PY
```

Read `side_effects`, not only `write` or the class letter. `create_note` has
`"write": false`, yet creates a note in Notes.app. Read the function too: the
contract is a claim, and a changed tool may no longer match it.

| Side effects | How to call it |
| --- | --- |
| None | from this checkout, step 3 |
| Writes files | from an isolated copy, step 4 |
| Opens apps, uses the clipboard, screen, voice, power or shell | only with explicit approval |
| Calls OpenAI or another paid service | only with explicit approval |

An isolated copy does not contain the last two groups. For those, probe only
input that is rejected before the effect, and report the rest as not tested.

## 3. Call the checkout

The probe script comes with the shared skill `mq-verify-runtime` in mqobsidian.
It starts a private server over stdio:

```bash
PROBE="$HOME/.claude/skills/mq-verify-runtime/scripts/mcp-probe.py"   # or .codex
cd mq-mcp
uv run --no-sync python "$PROBE" --call check_port '{"port": 1}' -- python server.py
```

Exit 0 means the tool answered, 1 a tool error, 2 bad usage. Some tools return
an error as ordinary text with exit 0, so read the text as well.

For HTTP routes, use a separate port and stop only that process:

```bash
MQ_MCP_TRANSPORT=streamable-http MQ_MCP_PORT=18765 \
  .venv/bin/python server.py & PID=$!
sleep 6
curl -s localhost:18765/runtime-identity
kill "$PID"
```

`commit` must equal `git rev-parse HEAD`, and `source_path` must be this
checkout. Uncommitted changes are not visible in `commit`.

## 4. Call a writing tool in an isolated copy

mq-mcp stores learnings, reviews and memory below its own repo root, and brain
notes in the vault. A copy with a temporary `HOME` keeps both away from the real
ones. From the repo root:

```bash
PROBE="$HOME/.claude/skills/mq-verify-runtime/scripts/mcp-probe.py"   # or .codex
PY="$PWD/mq-mcp/.venv/bin/python"
D="$(mktemp -d)"; mkdir -p "$D/repo" "$D/home/mqobsidian"
git ls-files -z --cached --others --exclude-standard | xargs -0 tar -cf - | tar -xf - -C "$D/repo"
cd "$D/repo/mq-mcp"
env -u MQ_OBSIDIAN_DIR HOME="$D/home" MQ_MCP_LOCAL_REPOS= MQ_MCP_ALLOWED_PATHS= \
  OPENAI_API_KEY= "$PY" "$PROBE" --call record_learning \
  '{"task": "verify", "lesson": "isolated", "validation": "none", "repo": "mq-mcp"}' \
  -- "$PY" server.py
```

The copy includes uncommitted files, but not ignored ones. Check that the file
was written below `$D`, and that `git status --short --ignored` is unchanged in
the real repo and vault.

## 5. Try to break it

* A missing field, a wrong type and an unknown tool name.
* For path tools: `../../outside.txt`, an absolute path, `.env` and a symlink out
  of the repo. Each must be refused with nothing written.
* The same call twice.

## 6. Is the change live?

```bash
curl -s localhost:8765/runtime-identity
```

`source_path` shows which checkout the service runs from. It can be another one
than this. `commit` was read when the process started, so a later pull does not
change it. Restart the service only with explicit approval.

## 7. Report

Give the verdict PASS, FAIL, BLOCKED or SKIP, the claim, each call with its
answer, the probes, and what was not tested. State whether the answer came from
the checkout, an isolated copy or the running service. Remove private paths
before sharing.
