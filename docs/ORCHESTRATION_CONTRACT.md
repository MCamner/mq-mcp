# mq-mcp Orchestration Contract

This document defines the formal boundary between mq-mcp and its callers —
primarily mq-agent, but also Claude Desktop, the OpenAI bridge, Codex, and
any other MCP client.

The boundary is not aspirational. It is enforced structurally:

* Path resolvers reject access outside declared roots (ADR-001)
* No tool commits or pushes git state (ADR-002)
* Every tool has a declared safety class (ADR-003)
* Every tool output has a predictable structure (PHI-001)

Authoritative identity contract: `docs/RUNTIME_CONTRACT.md`
Architecture memory: `architecture_memory/`
Last updated: 2026-06-15 (v1.12.0).

---

## 1. Invocation contract

### What callers may do

* Invoke any tool by name with the declared argument types.
* Rely on tool output being a `str` (plain text or structured text).
* Pass file paths as repo-relative strings (not absolute paths).
* Set environment variables listed in `docs/architecture/SYSTEM_OVERVIEW.md`
  to configure runtime behavior.

### What callers must not do

* Pass absolute filesystem paths directly — resolvers will reject them unless
  they fall within `MQ_MCP_ALLOWED_PATHS`.
* Invoke Class C or D tools without explicit user confirmation in the calling
  orchestrator.
* Assume that a Class A tool has no side effects on external systems —
  review tools make OpenAI API calls which are billable and rate-limited.
* Chain tool calls that together produce a git commit or push — each tool is
  independently scoped; the chain does not inherit a broader permission.

### Approval gate model

| Tool class | Caller action required                                    |
| ---------- | --------------------------------------------------------- |
| A          | None — safe to auto-invoke                                |
| B          | None — safe to auto-invoke (may make network calls)       |
| C          | Explicit user approval — writes files                     |
| D          | Explicit user approval — opens apps or runs subprocesses  |

---

## 2. Return contract

### Output structure

All tools return a `str`. Callers must not assume JSON unless the tool
explicitly documents `--json` or `json=True` output.

Error returns always begin with `{tool_name} failed:` or `ERROR:`.
A caller that receives output starting with these prefixes must treat the
call as failed and not parse the remainder as success output.

Structured output that can be machine-parsed:

* `detect_architecture_drift` — `[SEVERITY] location\nbody` blocks
* `review_file` / `review_diff` / `review_repo` — `[SEVERITY] file:line\nbody` blocks
* `validate_orchestration_contract` — `[PASS]` / `[FAIL]` / `[WARN]` lines
* `review_patch` — `{"ok": true|false, ...}` JSON response

### Severity labels

Review tools use a fixed severity vocabulary. Callers that parse review output
must handle exactly these labels (case-sensitive):

```text
RISK · ARCHITECTURE · WARNING · MISSING · SUGGESTION · NOTE
```

No other severity labels will appear in review output. If a label outside this
set appears, it is a contract violation in the review engine.

### Freshness guarantees

Context-building tools (`build_repo_context`) write to `review_engine/context/`.
These files are best-effort cache — callers must not assume they reflect the
current state of the repo without running `build_repo_context` first.

---

## 3. Side effect contract

### What mq-mcp guarantees it will never do automatically

* Commit to git
* Push to a remote
* Send network requests outside of explicitly declared API calls
  (OPENAI_API_KEY tools, `get_public_ip`, repo-signal CLI tools)
* Modify files outside `REPO_ROOT` and `MQ_MCP_ALLOWED_PATHS`
* Persist state in a location not declared in the tool docstring

### Declared persistent side effects

| Tool | Side effect | Location |
| ---- | ----------- | -------- |
| `review_file` | Saves findings | `review_engine/memory/review_history.json` |
| `build_repo_context` | Writes context + generated artifacts | `review_engine/context/`, `generated/architecture/` |
| `extract_coding_conventions` | Writes ADR file | `architecture_memory/decisions/` |
| `record_architecture_decision` | Writes ADR file | `architecture_memory/` |
| `update_repo_file` | Modifies repo file | caller-specified path |
| `edit_image` | Modifies image file | caller-specified path |
| `take_screenshot` | Writes PNG | `~/Desktop/` or caller-specified |
| `set_clipboard` | Modifies clipboard | macOS clipboard |
| `store_semantic_memory` | Writes knowledge item | `semantic_memory/store.json` |
| `bootstrap_semantic_memory` | Writes doc summaries | `semantic_memory/store.json` |
| `export_symbol_index` | Writes symbol map | `generated/symbols/symbol_index.json` |
| `risk_review_file` | Saves findings | `review_engine/memory/review_history.json` |
| `risk_review_diff` | Saves findings per file | `review_engine/memory/review_history.json` |
| `risk_review_repo` | Saves findings per reviewed file | `review_engine/memory/review_history.json` |
| `learn_queue_from_last_review` | Appends a pending learn candidate (never the curated store) | `learn_engine/memory/inbox.jsonl` |
| `mq_feedback_run` | mq-agent records one zero-effect experiment as feedback evidence | mq-agent feedback store (`~/.mq/feedback/`) |
| `shell_exec` | Runs an arbitrary shell command (env-gated; bridge approval) | local machine |
| `brain_record_decision` | Writes an ADR | `mqobsidian/decisions/` |
| `brain_record_review` | Writes a review summary | `mqobsidian/reviews/` |
| `brain_record_session` | Writes a session note | `mqobsidian/sessions/` |
| `brain_record_learning` | Writes a learned pattern | `mqobsidian/learn/` |
| `brain_promote_learning` | Promotes a lesson to verified | `mqobsidian/learn/verified/` |

Any tool not listed here has no persistent side effects.

---

## 4. Context flow

```text
mq-agent
  │
  ├── invokes tool with args
  │
  ▼
mq-mcp/server.py
  │
  ├── resolve_repo_file / resolve_allowed_local_file  [path boundary]
  ├── _load_review_contract()                         [contract selection]
  ├── _load_architecture_role()                       [context: arch map]
  ├── _build_rich_cross_file_context()                [context: callgraph]
  ├── ArchitectureMemory.format_context_block()       [context: ADRs]
  ├── ReviewMemory.format_past_context()              [context: history]
  ├── ContextSelector (budget cap, priority order)    [context assembly]
  │
  ├── OpenAI API call (if applicable)
  │
  └── returns str to caller
```

Context injected into model calls, in priority order:

1. Architecture decisions (relevant ADRs from `architecture_memory/`)
2. Past review findings for this file
3. Cross-file context (related file roles, symbols, last review)
4. Architecture role (one-line label from `architecture_map.json`)

The caller does not control context selection. mq-mcp owns context assembly.

---

## 5. Cross-repo contracts

These define what mq-mcp expects from each ecosystem partner and what it
provides back. These contracts are currently documented in prose; v1.3.0
makes them explicit and verifiable.

### mq-agent → mq-mcp

mq-agent is the orchestration layer. It may:

* Discover tools via MCP protocol
* Invoke any Class A/B tool without approval gates
* Invoke Class C/D tools only after presenting the tool's safety_notes to the user
* Read `tool_safety_report` to display safety classification
* Route review and architecture analysis requests to mq-mcp tools

mq-agent must not:

* Reimplement review logic locally
* Construct filesystem paths outside of tool arguments
* Assume mq-mcp maintains session state between calls
* Invoke tools in a sequence that collectively produces a git commit

#### Tool groups available to mq-agent (v2.0.0)

| Group | Tools | Class | Notes |
| ----- | ----- | ----- | ----- |
| Release gate | `release_gate_run` | A | Deterministic validation; no file writes |
| Learn system (read) | `learn_status`, `explain_learned_pattern`, `search_learned_patterns`, `learn_hygiene` | A | Read-only access to learn memory |
| Learn system (extract) | `learn_extract_from_last_review` | B | Dry-run; reads review memory + optional Ollama call |
| Ollama learn | `ollama_learn_status`, `ollama_learn_extract` | B | Network read from local Ollama; no persistent write |
| Zephyr (architecture) | `zephyr_validate`, `zephyr_review`, `zephyr_analyze`, `zephyr_diff` | B | Proxy to zephyr-workbench CLI; path-safe; no file writes |
| Image analysis | `image_observe_architecture`, `image_analyze_ui`, `image_analyze` | B | Proxy to mq-image CLI; path-safe; local or cloud vision backend |
| Model routing | `mq_route_inspect`, `mq_context_pack`, `mq_route_verify`, `mq_route_report` | B | Validated read-only bridge; mq-agent owns routing policy |
| Model routing (shadow) | `mq_route_shadow` | C | Same bridge, but mq-agent appends the outcome to its evidence store |
| Feedback (read) | `mq_feedback_status`, `mq_feedback_report`, `mq_feedback_compare`, `mq_feedback_inspect`, `mq_feedback_candidates` | A | Read-only bridge to mq-agent's Feedback Engine; candidates are proposals and never activate policy |
| Feedback (run) | `mq_feedback_run` | C | Bounded zero-effect experiment; mq-agent writes the evidence record |
| Learn system (queue) | `learn_queue_from_last_review` | C | Appends a pending candidate to the learn inbox; promotion still goes through `record_learning` |
| Review | `risk_review_repo` (A), `review_perception` (B) | A/B | Bounded repo risk review that saves to review memory; perception review of validated `perception.v1` evidence via OpenAI |

All group B tools make network calls (OpenAI or Ollama) but produce no persistent side effects.
Authoritative safety metadata: `docs/TOOL_SAFETY.md`.

### repo-signal → mq-mcp

repo-signal provides read-only repository intelligence:

* `repo_signal_analyze` / `repo_signal_checklist` / `repo_signal_inspect` /
  `repo_signal_doctor_json` — mq-mcp proxies these as Class B tools
* Expected output: structured text or JSON from repo-signal CLI
* repo-signal v1.1.0+ writes packs to `.repo-signal/exports/`;
  `callgraph_builder._try_merge_repo_signal_packs()` merges them automatically

mq-mcp must not: duplicate repo-signal's graph-building logic.

### mq-hal → mq-mcp

mq-hal provides runtime and model health summaries:

* `hal_repo_report` — mq-mcp proxies as Class D (runs mq-hal CLI)
* Expected output: text report from mq-hal

### zephyr-workbench → mq-mcp

zephyr-workbench provides model-based architecture analysis:

* `zephyr_validate` — schema + internal consistency check for architecture YAML
* `zephyr_review` — all findings in severity order; optional focused template
* `zephyr_analyze` — full intelligence analysis (anti-patterns, risks, dependencies)
* `zephyr_diff` — structured diff between two architecture versions

All four are Class B (subprocess; no persistent writes). Path safety enforced by
`resolve_allowed_local_file`; configure external roots via `MQ_MCP_ALLOWED_PATHS`.
Override binary path with `ZEPHYR_BIN` env var.

mq-mcp must not: duplicate zephyr's scoring or lifecycle logic.

### mq-image-analyze → mq-mcp

mq-image-analyze provides visual analysis:

* `image_observe_architecture` — architecture diagram → `visual_architecture_observation.v1` JSON
* `image_analyze_ui` — UI screenshot → layout, contrast, hierarchy, accessibility JSON
* `image_analyze` — general image → objects, style, composition JSON

All three are Class B (subprocess; no persistent writes). Binary resolved via
`MQ_IMAGE_BIN` env or `~/mq-image-analyze/.venv/bin/mq-image`.
`image_observe_architecture` output should be passed as context to `review_repo`
or `review_file` for enriched architecture review.

mq-image-analyze's own MCP server has more tools than these three. mq-mcp
proxies only the ones that feed its review role. `image_perception` stays
unproxied on purpose: its `perception.v1` record reaches mq-mcp as evidence
through `review_perception`, which never reopens the image (see
`docs/architecture/REVIEW_PIPELINE.md`). `extract_palette`, `reverse_prompt`,
`compare_images` and `image_ocr` are not review inputs; callers that need them
use mq-image-analyze directly, as mq-agent does through its HTTP bridge.
Proxying another tool needs a review use case, not parity.

### mq-mcp → callers (output contract)

mq-mcp guarantees to callers:

* All tool output is a `str`
* Error output begins with `{tool_name} failed:` or `ERROR:`
* Review output uses the fixed severity vocabulary
* No output contains API keys, tokens, or local machine paths in cleartext
* Tool names are stable across patch versions; breaking renames require a minor bump

### mq-mcp (Bridget) → mq-agent (workflow delegation)

`bridget --workflow "<goal>"` is a thin operator entrypoint that *delegates* to
`mq-agent workflow`. It does not make mq-mcp an orchestrator:

* Bridget may map the goal to one known template (deterministic keyword map),
  identify the repo, ask mq-agent to `plan`, present it, and — after explicit
  approval — ask mq-agent to `run` it and present the result.
* Bridget must not hold run state, retry, write workflow state, select tools, or
  bypass tool policy. All orchestration and state remain in mq-agent.
* Bridget may also run three read-only mq-agent commands directly after the same
  explicit approval: `fix-ci <repo>`, `stack status` and `pr review <n> --repo
  <repo>`. Bridget builds their argv and never adds a write flag (`--approve`,
  `--post`).
* Recursion is denied: Bridget refuses to start a workflow when
  `MQ_WORKFLOW_DEPTH` is set, and sets it in the mq-agent child env. A
  `run_mqlaunch_*` tool may not start `mqlaunch flow`.

---

## 6. Profile access model

Each profile in `profiles/` declares a `recommended_tools` list that restricts
which tools the profile's client should invoke. Profiles are not enforcement
mechanisms — they are guidance. Enforcement is the client's responsibility.

| Profile | Intended caller | Max tool class |
| ------- | --------------- | -------------- |
| `read-only.json` | Any read-only client | A |
| `repo-only.json` | Repo-focused client | A/C |
| `claude-desktop.json` | Claude Desktop | A/B |
| `codex.json` | OpenAI Codex | A/B |
| `openai-bridge.json` | OpenAI bridge | A/B |
| `developer.json` | Local developer | A/B/C/D |
| `local-macos.json` | Local macOS workflows | A/B/C/D |
| `mq-agent.json` | mq-agent orchestrator | A/B |

`validate_orchestration_contract` checks that profiles declaring a max class
do not include tools above that class in their `recommended_tools`.

---

## 7. Guarantees

The following are always true regardless of tool, caller, or configuration:

1. No tool reads or writes outside `REPO_ROOT` unless `MQ_MCP_ALLOWED_PATHS` is set
2. No tool executes a dynamically-constructed shell command
3. No tool commits or pushes git state
4. No tool output contains redactable secrets in cleartext
5. All tool names registered in `@mcp.tool()` appear in `docs/TOOL_SAFETY.md`
6. All tools with `write: true` or `subprocess: true` in `tool_contracts.json`
   are classified Class C or D. `write: true` is allowed for Class D subprocess
   tools when the subprocess may create local artifacts, such as diagnostic
   bundles.
7. Class C learn/bootstrap, brain writes, inbox writes, feedback runs and shadow
   routing are intentionally profile-free: explicit user-invoked writes, never
   automated profile defaults. This includes `learn_inbox_drop`,
   `learn_queue_from_last_review`, `mq_feedback_run`, `mq_route_shadow`,
   `brain_record_decision`, `brain_record_review`, `brain_record_session`,
   `brain_record_learning` and `brain_promote_learning`.
8. Every tool call is stateless with respect to prior calls — no implicit session

These guarantees are verified by `validate_orchestration_contract` and
`detect_architecture_drift`.

---

## 8. WARN acceptance policy

`validate_orchestration_contract` and `detect_architecture_drift` emit `[WARN]`
findings that do not block a release but signal potential drift.

### When a WARN is acceptable

| WARN | Acceptable when |
| ---- | --------------- |
| `ORCHESTRATION_CONTRACT.md older than server.py` | No new `@mcp.tool()` functions were added in the commits since the last contract update. The diff-aware message confirms this by listing no new tools. |
| `RUNTIME_CONTRACT.md older than server.py` | The changes to `server.py` were internal helpers, refactors, or bug fixes that do not affect the declared guarantees or tool surface. |
| `architecture_map.json older than server.py` | `build_repo_context()` has not been re-run since the last server.py change. Acceptable in development; run before a review or release. |

### When a WARN requires action

* WARN lists specific tool names as "new tools since last contract update" → update the contract.
* WARN fires after adding a new tool class or safety boundary → update `RUNTIME_CONTRACT.md`.
* WARN persists across multiple commits with new tools → treat as FAIL for release purposes.

The release gate (`scripts/release-check.sh`) does not block on WARNs, but
they should be reviewed and resolved before tagging a release.
