# Changelog

## [Unreleased]

## [2.5.1] - 2026-12-30

### Fixed

* `uv tool install ./mq-mcp` works again; the package build failed in v2.5.0.
  Local CLI installation explicitly packages `main` and `codegraph_health`,
  with a project-local README. The installed command resolves its checkout
  through `MQ_MCP_HOME` or local installation metadata instead of treating
  site-packages as a repository. The CLI wheel remains checkout-bound (#192).
  `uv sync` and `uv run` now build the project, which needs `setuptools` from
  the network or the uv cache; run `uv sync` before restarting a service.
* `doctor` reports an absent optional CodeGraph daemon as `inactive` without
  downgrading a current index. Advertised-but-unreachable daemons, permission
  failures, timeouts and malformed handshakes remain diagnostic failures (#192).

## [2.5.0] - 2026-12-30

### Added

* Approved PR merge in two tools. `github_merge_preflight` (class B) reads a
  GitHub.com PR, its checks and the branch policy. `github_merge_approved`
  (class D) squash-merges exactly the approved commit, once, and only with an
  approval created in mq-agent. It is off unless the server starts with
  `MQ_MCP_ALLOW_GITHUB_MERGE=1`, and workflow plans cannot call it. It needs a
  mq-agent with `follow-up continuation`, which v1.42.1 does not have; without
  it, no merge is made. See `docs/APPROVED_PR_MERGE.md` (#187).

### Fixed

* `bridget --dependencies` and `bridget --hotspots` read CodeGraph's real edge
  columns. They asked for columns that do not exist and hid the error, so both
  always came back empty. A failed query is now reported on stderr (#188).
* `open_repo_terminal` opens repositories whose path contains a space. It passes
  the path to `osascript` as an argument and quotes it for the shell, as
  `open_terminal` does, and reports when `osascript` fails (#185).
* `.mq/repo-contract.json` declares `release_mode: pull_request`. `main` requires
  passing checks, for admins too, so the direct push that `direct` allowed would
  be rejected after the release commit and tag already existed locally (#189).
* `release.sh` reads `release_mode` and refuses a live release unless it is
  `direct`. It pushes to `main`, and used to find out that this is not allowed
  after it had created the commit and tag. `--dry-run` still works (#190).

## [2.4.2] - 2026-12-27

### Security

* `show_notification` passes its text to `osascript` as arguments. Before, a
  double quote in the title, message or subtitle ended the string, and the rest
  ran as AppleScript, which can start shell commands. Bridget runs this tool
  without asking. The tool also reports when `osascript` fails (#182).
* `open_terminal` and `set_wallpaper` pass the path to `osascript` as an
  argument, and `open_terminal` quotes it for the shell. Before, a file or
  folder name with a double quote could run as AppleScript, and `open_terminal`
  could not open a path with a space. Both report when `osascript` fails (#183).
* `create_note` and `set_reminder` pass their text to `osascript` as arguments.
  Before, a backslash in the text could break the script or end the string, so
  that the rest ran as AppleScript (#181).

### Fixed

* The contracts for `create_note` and `set_reminder` say `write: true`, with the
  side effects `note-write` and `reminder-write`. They said `write: false`,
  although the tools create a note in Notes.app and a reminder in
  Reminders.app. Their workflow policy is now `step` approval and not
  retry-safe (#180).
* `POST /tools/{name}` answers 404 with `Unknown tool: <name>` for a tool that
  does not exist, as `GET /tools/{name}` already did. Before, it answered 500
  (#180).
* `POST /tools/{name}` answers 400 when the body is not a JSON object or the
  arguments do not fit the tool, and names the argument. Before, it answered
  500. An error raised inside a tool is still a 500 (#181).
* `create_note` and `set_reminder` answer `<tool> failed: <reason>` when
  `osascript` fails or gives no answer within 15 seconds. Before, they reported
  success either way (#181).
* `set_wallpaper` sets `picture of every desktop`. It used `desktop picture`,
  which System Events cannot resolve, so the wallpaper never changed (#183).
* Learn extraction through Ollama asks for a context of 16384 tokens, the same as
  review. It asked for 4096, and Ollama kept whichever size was requested first
  after a cold load for every later caller of the model (#173).
* `.mq/repo-contract.json` lists the review receipt and perception review
  schemas that mq-mcp produces (#174).

### Changed

* README, `docs/TOOL_SAFETY.md` and `docs/demo.md` list the `repo-status-json`
  mode of `hal_repo_report`, which the tool already supported (#165).

### Added

* Skill `verifier-mq-mcp`: verifies a tool or route change by calling this
  checkout as a private server. Writing tools run in an isolated copy, and the
  running service is only read (#179).
* `tests/test_profile_class_ceiling.py` runs the per-profile safety-class
  ceiling of `validate_orchestration_contract` in CI. Before, the check ran
  only when the tool was called, so a Class C or D tool added back to a
  restricted profile such as `codex` or `claude-desktop` kept CI green (#177).

## [2.4.1] - 2026-12-02

### Fixed

* Bridget marks a tool call as failed when the tool returns an explicit error
  but MCP `isError` is false: an exact `<tool> failed:` prefix, or a top-level
  JSON envelope with `error`, `ok: false`, or `error_code` with status `FAIL` /
  `UNAVAILABLE`. Prose that merely mentions an error is not matched. Repo
  command errors are now prefixed with the calling tool's name, the
  orchestration validator inspects returned strings and JSON payloads through
  the AST instead of a regex scan, and `docs/ORCHESTRATION_CONTRACT.md` lists
  the intentionally profile-free write tools (#158).
* `bridget --chat` supports line editing: arrow keys, up/down history (in
  memory only) and Ctrl-A/E work when stdin and stdout are terminals. Piped
  input keeps the raw read path (#160).
* An OpenAI API error no longer ends Bridget with a traceback. Out of credits,
  rejected key (401), rate limit (429) and connection errors each print one
  line. In `--chat` only the current turn ends and is removed from history;
  one-shot runs exit 1 (#161).
* Bridget's session card, `/status` and HUD show the number of tools the model
  can reach (direct functions plus those behind
  `bridget_call_overflow_tool`) instead of the OpenAI function slot count,
  which is capped at 128 (#162).

## [2.4.0] - 2026-11-15

### Added

* `review_patch(patch, mode, label)` reviews a unified diff passed as text
  under a review contract (`risk`, `security`, `architecture` or `comment`) and
  returns structured findings. It reads no file, resolves no path and writes no
  review memory, so a change from any repository can be reviewed; a diff over
  200 KB is refused rather than cut. Class A. mq-agent's
  `pr review --model-review` calls it.
* `bridget --workflow` maps goals to three read-only mq-agent commands besides
  the workflow templates: `fix-ci <repo>`, `stack status` and
  `pr review <n> --repo <repo>`. Bridget builds the argv and never adds
  `--approve` or `--post`; a keyword inside a longer matched phrase no longer
  makes a goal ambiguous (#154).

* `mq-mcp doctor` checks the optional CodeGraph integration: CLI version,
  index version and freshness, and a live daemon socket handshake. A leftover
  socket no longer reads as a healthy daemon, and a permission denial is
  reported as unknown. Install-readiness exit codes are unchanged, and nothing
  is started or repaired automatically (#152).
* The Pages front page is rebuilt around the tool contract: every tool by class
  with the consent-gated ones marked, numbers and version regenerated from
  `docs/tool_contracts.json` by `scripts/render-pages-tool-grid.py`, and the
  claim that all tools are sandboxed to the repository root removed, since it
  was no longer true (#148).

### Security

* The MCP server no longer passes `OPENAI_API_KEY` to every subprocess it
  starts (#143). At startup it resolves the key once (environment, else the
  `mq-openai-api-key` Keychain item) through `review_engine/openai_credential.py`
  and removes it from `os.environ`. Only `run_mqlaunch_ask` and `image_analyze`
  in `cloud-verify` mode hand it to their child process. `mqlaunch doctor`,
  `selftest`, git, `shell_exec`, mq-hal, repo-signal and the mq-agent bridges
  no longer inherit it; mq-agent and mqlaunch resolve it from Keychain
  themselves where they need it. This server change ships in the next
  release. The launchd configuration no longer exports the key; that was
  changed in the local deployment and is not part of this repository's
  code. #143 is closed.

### Fixed

* Review tools report their provider default correctly. `model_runtime`
  defaults to OpenAI, but four review tool docstrings said local Qwen and
  `tool_registry` reported review tools as keyless. Set
  `MQ_MCP_REVIEW_PROVIDER=ollama` to review locally (#151).
* `review_repo` reviews source files before tests; tests are reviewed once no
  source file is left. Two test entries were removed from the learn store
  (#151).
* The post-commit learn hook queues candidates again. Nothing had been queued
  between 2026-07-04 and 2026-11-11: the hook ran uv outside the `mq-mcp/`
  project, so `requests` was missing; nothing refreshed the 24-hour repo-signal
  symbol index; and evidence grounding dropped true quotes that the model had
  rejoined across a line break or wrapped in quotation marks. The hook now
  targets the project, refreshes the export before extracting, and pins the
  commit SHA before going to the background.
* A commit made while Ollama or the repo context is unavailable is no longer
  lost. The hook says so on stderr, the SHA is kept in
  `learn_engine/memory/pending-commits.txt`, and a later run analyses it.
* A low-signal extraction is retried, up to three per commit. The local model
  returned different answers for an identical prompt despite a fixed seed; the
  cause is not established. The log records what the model itself answered.
* Commits that only change `learn_engine/memory/` are skipped without calling
  the model.
* Commits that change no files (empty or merge commits) are skipped without
  calling the model; with the low-signal retry each one cost three model calls.
* `docs/LEARN_CONTRACT.md` describes evidence grounding as implemented and
  documents the post-commit hook.
* `run_mqlaunch_selftest` no longer fails delegated workflows by timing out.
  `mqlaunch selftest` takes about two minutes, the tool allowed 15 s, and the
  timeout came back as `[exit 1 (failures)]`. Selftest now gets 300 s, and a
  timeout in any `run_mqlaunch_*` tool returns exit 124, labelled
  `[exit 124 (timed out)]` (MCamner/mq-agent#438).

## [2.3.1] - 2026-11-01

### Added

* `MQ_BRIDGET_CONTEXT_DIR` redirects Bridget's session stores (default
  `~/.mq`). The model-backed smoke checks use a temporary directory, so they no
  longer write to or read from the operator's history.

### Fixed

* Model-backed Bridget smoke checks moved to `scripts/check-bridget-smoke.sh`.
  A missing key exits 2 and `validate.sh` reports it as SKIPPED in its final
  line; previously the README smoke printed OK even when the run failed, and
  the face-trigger check printed OK after a FAIL. A key in Keychain is now found
  without reading it (no `-w`); `scripts/bridget` reads it into its own process.
* `bridget --dashboard` counts what it names. Delegations are `--workflow` runs,
  which are now logged when handed to mq-agent; previously any summary that
  mentioned "mq-agent" counted. `learning recorded` counts `record_learning` /
  `brain_record_learning` calls instead of matching answer text. `history hits`
  (a duplicate of sessions) is removed; `context hits` and `accepted learning`
  are renamed to `sessions in prompt context` and `lessons in store (all
  sources)`. The keys in `~/.mq/bridget_memory/metrics.json` change with them;
  no MQ repo reads that file.

### Changed

* ROADMAP closes Bridget Phase 7: over 75 real sessions, usage does not justify
  more memory or surface. Each unused Bridget flag is mapped to its dependencies
  and overlaps; none is deprecated.

## [2.3.0] - 2026-11-01

### Added

* `mq_stack_cockpit` returns `mq-agent stack cockpit --json` unchanged: version,
  branch, dirty state, contract, release gate, unreleased work and next action
  for every mq-stack repo in one read-only call. Class A through a new fixed
  `mq_agent_stack_bridge`; failures return a redacted `mq.stack-tool-error.v1`.

* `quit_app` asks one running macOS app to quit by bundle id; `force=True`
  sends SIGKILL to the single pid System Events reported if the app has not
  exited within 5 s. The name is passed as osascript argv, never as script text;
  Finder, Dock, loginwindow, SystemUIServer and WindowServer are refused.
  Class D, so Bridget's approval gate asks before every call.
* `list_skills` / `load_skill` (Class B, read-only) expose Bridget skills from
  `bridget_skills/` and absolute `MQ_MCP_SKILL_DIRS` entries. Names are looked
  up in the skill index, never joined into a path; symlinks out of a root and
  files over 20 KB are skipped. Bridget lists skill names in its system prompt
  and loads steps only when a request matches. First skill: `avsluta-dagen`.

### Changed

* Bridget chat console refreshed: live tool activity while a request runs, and
  the name prompt restyled as the session card with the same width formula.
  Colour only when both streams are terminals and `NO_COLOR` is unset; piped
  mode is unchanged.
* `docs/ORCHESTRATION_CONTRACT.md` explains why mq-mcp proxies three of mq-image-analyze's eight
  MCP tools.

### Fixed

* HTTP tool execution runs off the request event loop, keeping health checks responsive during blocking model calls while preserving serialized tool writes.
* Bridget's approval card shows every argument of a gated tool, one line each
  with control characters replaced and values cut at 60 columns. Previously
  only `shell_exec` showed its arguments without answering `visa`.
* Bridget stays within OpenAI's 128-tool limit: tools beyond 127 are reached
  through one `bridget_call_overflow_tool`, which checks the target against
  discovered tools and still passes the approval gate.
* Ctrl-C at Bridget's name prompt cancels entry; under asyncio SIGINT only
  scheduled a cancellation while the blocking read restarted.
* Bridget draws the name frame only after terminal echo is off, so a name typed
  immediately no longer leaves the top border above the session card.

## [2.2.0] - 2026-10-24

### Fixed

* The optional mq-learn Modelfile now derives from `qwen3.5:9b` instead of
  `llama3.2`. Its grounding, JSON and runtime-owned storage constraints remain
  intact. Documentation distinguishes the default model from the optional alias;
  this change does not rebuild a model or restart a service.

### Removed

* `mq-mcp/providers/ollama_provider.py` and `docs/OLLAMA_PROVIDER.md`.
  Nothing imported the module; the learn tools call Ollama through
  `learn_engine.py`, and the doc's claim that `server.py` used the provider
  was not true. It was also the last Ollama caller that did not send
  `think: false`. `schemas/review_summary.schema.json` stays: its `$id` is
  published.
* Four mypy cache files under `.mypy_cache/` and `mq-mcp/.mypy_cache/`, added
  in May although `.gitignore` already ignored the directory. Nothing read
  them, and they carried absolute paths from one machine.

### Changed

* Learn extraction waits up to 180 s for Ollama instead of 30 s
  (`OLLAMA_LEARN_TIMEOUT_SECONDS`). The first call after Ollama unloads the
  model includes the load: measured on qwen3.5:9b with a 330-file repo context,
  38.9 s cold versus 5.7-6.4 s warm. The old limit made every cold call report
  "provider unavailable". `num_predict` still bounds generation.

* `.repo-signal/exports/` is no longer tracked and is gitignored. Learn accepts
  `symbol_index.json` only when it is under 24 hours old and names the checkout
  directory, so the committed copy (from 2026-05-28) could never be used: a
  fresh clone always got `source: none`, and every refresh showed up as a
  modified tracked file. Regenerate per checkout with
  `repo-signal export . --symbol-index`. The release gate already treats a
  missing export as a warning; `release-check.sh` stays READY.

### Added

* `build_repo_context(repo_path=...)` writes review context for another
  allowlisted repo. Review reads `generated/architecture/architecture_map.json`
  from the repo under review, but until now only mq-mcp could build it, so a
  review of any other repo always ran with context `missing`. With
  `repo_path`, the tool writes only `architecture_map.json` and
  `ownership_map.json` there, and refuses unless git ignores both (a tracked
  file, a missing ignore rule and a non-repo all refuse), so it never leaves
  changes to commit. Review itself still writes nothing (ADR-008). Without
  `repo_path`, behaviour is unchanged.

* Learn inbox candidates have a stable `candidate_id`, derived from the row's
  content so existing rows need no migration. `learn_inbox` shows it, and
  `learn_inbox_draft` and `learn_inbox_drop` accept it as an exact selector
  next to `commit` and `pattern_name`. The new Class C tool
  `learn_queue_from_last_review` runs the last-review extraction and queues a
  medium/high-confidence candidate in the pending inbox, returning its ID;
  refusals, placeholders and low confidence are not queued, and the curated
  store is never written. This gives mq-agent an explicit candidate to store
  (`learn store <candidate-id>`) instead of guessing `record_learning`
  arguments. A draft for a queued review candidate names that candidate's repo
  instead of always `mq-mcp`.

* `mq-mcp.tool-surface.v1` (`contracts/tool_surface.v1.json`): every registered
  tool with its ADR-003 class and the parameters it accepts (name, JSON types,
  required) plus a `signature_sha256`. Generated from the in-process FastMCP
  registry by `scripts/export_tool_surface.py`; `tests/test_tool_surface.py`
  fails when the committed file is stale, so CI and `release-check.sh` both
  enforce it. Consumers such as mq-agent's stack compatibility gate can check
  their calls without a running server, which may lag `main`. A registered tool
  with no class in `docs/tool_contracts.json` fails the export instead of being
  published as unknown. Declared in `.mq/repo-contract.json` under `contracts`
  and `compatibility.produces`.

* Release Gate v2 results are validated against their published schema,
  `contracts/release_gate_v2.schema.json`, for pass, warning and blocked runs.
  The schema was the documented shape (mq-agent carries a copy) but nothing
  checked the result against it.

* Optional `mq.review-receipt.v1` output for file, diff, repo, and risk
  reviews. A receipt binds the result to the exact git commit and source bytes
  observed by mq-mcp, records the reviewing runtime identity, and refuses the
  binding if the source changes while the review is running. Receipt generation
  is read-only and does not persist a file.

## [2.1.0] - 2026-09-12

Bridget runtime, evidence and provenance integrity, and deterministic
isolation. Bridget gains a credential model, an approval gate that reads what
a call leaves behind, and a session that survives bad input; mq-mcp becomes the
first producer of runtime identity; learn extraction refuses evidence it cannot
verify and says where the evidence it does accept came from; and the test suite
stops depending on, or mutating, ambient repository state.

### Added

* Bridget roadmap follow-through: bounded session-context injection, per-day
  session logs, `--forget`, `--learn-last` preview, `--dashboard`, quiet/status
  CLI affordances, read-only CodeGraph symbol/dependency/hotspot lookups, and
  explicit Bridget/mq-agent/mqobsidian boundary docs.

* mq-mcp is the first producer of `mq.runtime-identity.v1`. mq-agent's runtime
  provenance could compare a checkout, an installed runtime and a release, but
  had no running process to compare against. The identity is captured when the
  process starts, not read from disk per request: a process started from commit
  A and still running after the checkout moved to B reports A, because
  answering B would describe the working tree instead of itself and conceal the
  drift a consumer is asking about.

* Read-only routing tools (`mq_route_inspect`, `mq_route_report`,
  `mq_route_verify`) expose mq-agent's route decisions through MCP, with
  self-contained contract fixtures.

* `ADR-007`: repository-specific learn extraction does not silently fall back
  from repo-signal evidence to a git subprocess. Missing or stale evidence
  keeps failing closed. The ADR records the preconditions — visible provenance,
  declared safety class, deterministic repo-scoped invocation, and tests — that
  must move together before a fallback can be reconsidered.

* Pushing a `v*` tag publishes the GitHub release. Notes come from that
  version's CHANGELOG section, never from the commit range: where a tag was
  placed late the range describes the wrong work. Publication by hand is a step
  that gets skipped — mq-hal shipped v2.3.0 and v2.4.0 as tags nobody released,
  unnoticed for a month.

* The repo's skills are discoverable by Claude Code and Codex through relative
  symlinks under `.claude/skills/` and `.agents/skills/`, so a fresh clone is
  wired the same way. The MQ convention keeps skills in `skills/`, which no
  agent searched.

### Changed

* Bridget gates tool calls on effect, not on class letter. The bridge exposed
  all 122 model-facing tools while the approval gate stopped only `shell_exec`,
  so `update_repo_file`, `run_mqlaunch`, `edit_image` and `open_in_app` — four
  names SAFETY_MODEL.md lists under high-risk areas — ran without consent.
  `bridget_safety` reads `docs/tool_contracts.json` and gates on what a call
  leaves behind: `write: true` always, Class D unless its only effect is on
  screen, and anything absent from the contract. Gating on the class letter
  would have caught 53 tools including `set_volume`; gating on `subprocess`
  would have caught `git_status`, which shells out and changes nothing. The
  effect rule gates 41 of 130 and leaves 39 read-only subprocess tools silent.

* Bridget reads its OpenAI credential from the macOS Keychain. The API secret
  is out of the environment template.

* `ollama_learn_extract` and `learn_extract_from_last_review` reject
  repo-context evidence that is not demonstrably current. A
  `.repo-signal/exports/symbol_index.json` export is accepted only when
  `generated_at` is timezone-aware, no more than 24 hours old, and no more than
  5 minutes in the future. Evidence that is missing, malformed, stale,
  materially future-dated, or from another repository yields a deterministic
  `unknown` / `low` refusal with empty evidence instead of grounding the model
  in unverifiable context.

* Both extraction previews print a `repo context:` block above the evidence,
  naming the source that produced it: a verified repo-signal export (with
  schema, repo, `generated_at` and file count), no verified export at all, or a
  snapshot carrying some other provenance header, which is labelled unverified
  rather than inheriting the repo-signal label. This satisfies the first
  precondition in `ADR-007`; the fallback logic, safety classes and tool
  contracts are unchanged, and the `PROVENANCE` line sent to the model is
  byte-identical.

* `review_file` and `review_repo` send numbered source and verify what the
  model claims. Findings are checked against the syntax tree and anchored to
  where their subject is defined, and what is dropped is reported rather than
  swallowed. Files over 200 KB are chunked instead of refused, which had made
  the largest file in a repo the one nothing reviewed.

* `mcp` is constrained to `>=1.27.1,<2`. mcp 2.0 removed `mcp.server.fastmcp`,
  which `server.py` imports `FastMCP` from. `uv.lock` already held this repo at
  a working version, but a lock records one resolution rather than a rule — an
  open bound would have accepted 2.x the moment anyone regenerated it, in the
  stack's central MCP server. The same open bound left mq-image-analyze red for
  nine days. The boundary is also declared in `.mq/repo-contract.json` so
  mq-agent's stack compatibility gate can compare it across repositories.

* `.mq/repo-contract.json` declares `release_mode: direct`. Branch protection
  is data the release tool reads before it mutates, rather than a push error it
  discovers afterwards. Undeclared repos stay blocked by design.

### Fixed

* `mq_route_shadow` declares the write it performs. mq-agent's `route shadow`
  began appending every outcome to its local evidence store, so the tool
  stopped being read-only while `tool_contracts.json` still said
  `class B, write: false, side_effects: []` and the docstring, README,
  TOOL_INDEX and TOOL_SAFETY all claimed it stored nothing. The bridge also
  pinned `--timeout 30`, undoing an upstream raise to 180s: real material takes
  30-90s, so grounded runs were being recorded as `model-unavailable` — false
  evidence in the store the promotion gate reads.

* Runtime provenance trusts the recorded system, not the shape of the string.
  The producer's hex filter checked the revision and never the VCS that
  produced it, so an `svn` revision of seven hex-valid characters became a
  commit and made the identity `verified`. `recorded_commit()` now requires
  `vcs == "git"`, and `usable_commit()` uses `fullmatch`, because `$` also
  matches before a trailing newline.

* One bad byte on stdin ends a turn, not the session. Under a normal UTF-8
  locale the REPL read stdin raw, so a paste carrying latin-1 or a multibyte
  sequence cut in half raised `UnicodeDecodeError` inside readline, escaped
  through the MCP client session and killed the bridge with a nested
  `ExceptionGroup` traceback that never said the fix was to retype the line.
  stdin now decodes with `errors="replace"`.

* The release-notes reader fails instead of publishing a truncated section. It
  previously cut a section over 120,000 characters and published the remainder,
  quietly breaking the rule the design rests on — that what reaches the release
  page is exactly the changelog section. Missing, empty and oversized sections
  all fail loudly; a correct section is published verbatim.

* The docs gates require their inputs before reporting PASS, so a missing file
  can no longer be mistaken for a passing check.

* Learn extraction normalizes ungrounded provider output to `unknown` / `low`
  rather than presenting it as a confident pattern, and the Ollama extraction
  prompt is hardened against instructions embedded in review findings.

* The test suite no longer writes `review_engine/memory/review_history.json`.
  Tests reached the tracked store through `ReviewMemory`'s default argument,
  which bound the module constant at import and could not be redirected, so a
  full suite run left the working tree dirty and `git add -A` would have
  committed generated review history. The default now resolves on call, every
  test gets its own store, and the tracked file is hashed across the session so
  a future write path fails the run rather than being noticed by hand. Where
  reviews are kept in normal use is unchanged.

## [2.0.2] - 2026-07-19

### Fixed

* Fix-forward from known-bad `v2.0.1`, whose release left the package,
  stability, tool-contract, and repo-contract version surfaces at `2.0.0`.

### Changed

* Added a root `release-check.sh` conforming to the `repo_release_check.v1`
  contract: `--json` emits the machine-readable verdict (`schema`, `repo`,
  `status`, `blockers`, `warnings`, `evidence`) on clean stdout and exits 0;
  human mode prints per-check ok/FAIL. It runs the read-only governance checks
  (contract/CHANGELOG/README version surfaces, runtime-truth, tool-contracts,
  semantic-memory, compileall) and deliberately does NOT run
  `scripts/release-check.sh`, which exports the tool registry (a write). Lets
  mq-agent's `stack release --all --preflight` read mq-mcp's release verdict.

### Added

* Bridget interactive session foundation (`mq-mcp/bridge.py`):
  * `bridget --chat` — an explicit interactive REPL. One MCP `ClientSession`
    and one system message stay alive for the whole session; tools are
    discovered once at start. Per turn: read a line → `run_turn` → print →
    keep context. Exits on `exit`/`quit`/`q`/Ctrl-D/Ctrl-C. Input is read from
    stdin and prompts/answers go to `/dev/tty` (falling back to stdout), so
    piped input works and output survives a captured stdout. Not the default —
    one-shot stays the default for scripts, aliases, and automation.
  * Multi-round tool loop (bugfix): `run_turn` now runs a bounded loop
    (`MAX_TOOL_ROUNDS = 10`) that passes `tools=` on every model call, so DO
    MODE can chain several sequential tool calls instead of one round plus a
    final answer. `--do` forces a tool only on the first round; per-command
    approval and the `--do`-gated `shell_exec` are unchanged.
  * REPL context-window management: rough token estimate, per-model budget
    (`BRIDGET_CONTEXT_BUDGET`), whole-turn-block trimming that never drops the
    system message and preserves tool_call/tool pairing, plus
    `MAX_MESSAGES` / `MAX_TOOL_OUTPUT_CHARS` truncation of oversized tool output.
  * REPL persistence: a `--chat` session is recorded once at exit (not per
    turn) as a single memory entry — last prompt/answer plus turn count,
    duration, tools across all turns, `do_mode`, `chat_mode` — so short
    sessions do not push older one-shot sessions out of the five-session
    rolling window. `bridget --history` tags REPL sessions with their turn
    count; `bridget --continue` surfaces the previous REPL session summary.
    One-shot history keeps its existing stored shape.
* `learn_inbox_draft` (Class A, read-only): standardizes the inbox-candidate →
  `record_learning` mapping. Selects exactly one pending candidate (commit SHA
  prefix and/or `pattern_name`) and returns a review-ready draft
  (`task`/`lesson`/`validation`/`risk`/`repo`/`source`/`tags`). Preview-first —
  it writes neither the curated lessons store nor the inbox queue, and
  `validation` is always emitted as a `MANUAL VALIDATION REQUIRED` instruction,
  never an auto-filled truth claim, so promotion stays a human decision. Backed
  by pure mappers in `learn_engine.py` (`build_record_learning_draft`,
  `draft_inbox_candidate`) and `tests/test_learn_inbox_draft.py`.

## 2.0.0 - 2026-06-15

Release Gate v2 + deterministic readiness.

### Added

* Release Gate v2: four new deterministic checks completing the v2.0.0 scope —
  `lint_type_quality` (optional `--lint-command`, warns when not run),
  `contract_drift` (blocks when `@mcp.tool()` count diverges from
  `docs/tool_contracts.json`), `unsafe_commands` (blocks ungated shell/eval/exec
  in server/bridge entrypoints; ignores string-literal pattern definitions and
  honors `# nosec`), and `perception_review` (read-only surfacing of
  mq-image-analyze risk signals). `release_gate_run` and `release-gate run` gain
  a `lint_command` / `--lint-command` argument.
* Skills: `learn-engine-maintainer` and `brain-maintainer` now own the learning
  engine and Obsidian second-brain surfaces.
* `scripts/check-skills.sh`: validates skill frontmatter, cross-references,
  referenced paths, and SKILLS.md sync; wired into the docs-consistency
  workflow. `--fix` regenerates SKILLS.md from frontmatter.

### Changed

* All skills now include an `## Evals` section (should/should-not-trigger).
* `integration-stack-maintainer` points to `generated/tool-index.json` instead
  of a hardcoded integration tool list.
* `docs-maintainer` no longer routes to the non-existent `repo-product-auditor`
  skill.
* CHANGELOG 1.11.0 entry corrected: brain tools are `brain_status` and
  `brain_record_decision/review/session/learning` + `brain_promote_learning`
  (not `insight/pattern/question`), image tools are `image_analyze`,
  `image_analyze_ui`, `image_observe_architecture` (not `image_ocr`/`image_diff`).

### Fixed

* `scramble_print` in `bridge.py` and `ask.py` now animates only on an
  interactive TTY. Piped or captured output (validate.sh, CI, logs) previously
  received the raw scramble bytes — three random characters plus backspace per
  visible character — which rendered as garbled text wherever backspaces are
  not interpreted.

## 1.11.0 - 2026-06-10

### Added

* Brain/Obsidian tools: `obsidian_writer` module with `brain_status` (Class A) and
  `brain_record_decision`, `brain_record_review`, `brain_record_session`,
  `brain_record_learning`, `brain_promote_learning` (Class C) — routes mq-mcp
  findings directly into the Obsidian second brain.
* Zephyr-workbench integration: 4 Class B MCP tools exposed via `zephyr_*` routes.
* mq-image-analyze integration: 3 Class B MCP tools (`image_analyze`,
  `image_analyze_ui`, `image_observe_architecture`) exposed as first-class mq-mcp tools.
* UMS tooling: `ums_command_catalog` (Class A) and `ums_audit_log` (Class A).
* repo-signal JSON tools: `repo_signal_report`, `repo_signal_suggest`,
  `repo_signal_positioning` — structured readiness output without shell parsing.
* Ollama provider scaffold: provider module, schemas, docs, and fixtures for optional
  local learn extraction (`models/ollama/Modelfile.mq-learn`, `docs/LEARN_OLLAMA.md`).
* mq-agent learn compatibility aliases: `learn_status`, `search_learned_patterns`,
  `explain_learned_pattern`.
* `learn_hygiene` tool and Release Gate v2 `learn_hygiene_pass` check — flags duplicate,
  invalid, low-confidence, and unvalidated learn records before release.
* `learn_extract_from_last_review` (dry-run) — extracts learn items from the most
  recent review without persisting.
* Release gate additions: learn hygiene gate, repo-signal readiness gate, perception
  artifact gate.
* `docs/LEARN_CONTRACT.md` — learn contract policy and optional Ollama extraction scope.

### Fixed

* Auto-load `.env` on server startup via `python-dotenv` — no manual export required.
* `record_learning` KeyError on result dict when key is missing.
* Unwrap single-key wrapper dict in `extract_learn_items`.
* Four static analysis errors in `server.py`.
* Registered 6 brain tools in safety docs and tool contracts.

## 1.10.0 - 2026-05-31

* Completed Runtime Truth + Safety Governance roadmap (Phases 1–9):
  * Phase 1: synced all version signals (VERSION, README badge, stability.json,
    tool_contracts.json), added GitHub releases v1.6.0–v1.9.0.
  * Phase 2: `scripts/check-runtime-truth.sh` — 9 deterministic checks wired
    into `scripts/validate.sh`.
  * Phase 3: `mq-mcp/tool_registry.py` with 11 tool categories; `mq-mcp tools
    --json/--safety/--markdown/--export`.
  * Phase 4: safety class enforcement in `check-tool-contracts.sh`; 30 new
    tests in `test_tool_contracts.py` and `test_safety_classes.py`.
  * Phase 5: five review contracts — `runtime-truth`, `safety-contract`,
    `release-readiness`, `memory-hygiene`, `orchestration-boundary`.
  * Phase 6: `semantic_memory/POLICY.md`, `schema.json`,
    `check-semantic-memory.sh`; `mq-mcp memory audit/count/list`.
  * Phase 7: `docs/orchestration-boundary.md`; Ecosystem section in README.
  * Phase 8: `scripts/release-check.sh` rewritten with 12 sections, CI check,
    `--dry-run`; `release.sh` calls gate as first step.
  * Phase 9: `export_release_state()`, `export_profile_index()`,
    `check-generated-artifacts.sh` (5 deterministic artifacts).
* Added `learning_status` MCP tool (Class A): learn layer stats by source,
  risk, and repo.
* Added `learn_from_review` MCP tool (Class C): creates a learning record from
  the last review findings for a file.
* Added `learn_from_diff` MCP tool (Class C): creates a learning record with
  current git diff as context.
* Added `bootstrap_learning_memory` MCP tool (Class C): seeds the learn layer
  from architecture memory ADRs; idempotent.
* Tool count: 91 → 95.

## 1.9.0 - 2026-05-29

* Fixed `_detect_security_patterns` false positives: Python string literals
  are now blanked via `tokenize` before pattern matching, preventing matches
  in description strings that mention the patterns they document. Only strings
  containing spaces are blanked; short values (API keys, tokens) are preserved.
  Shell files are scanned as-is. New `_blank_python_strings()` helper added.
* Added `list_review_skills` MCP tool (Class A): lists path-prefix routes,
  extension routes, and the security-mode override, with availability status
  for each skill file.
* Added `ADR-006`: documents risk analysis tools using pre-scan before API
  calls, CRITICAL severity reserved for risk/security modes, and string-literal
  stripping rationale.
* Added `§8 WARN acceptance policy` to `docs/ORCHESTRATION_CONTRACT.md`:
  table defining when each WARN is acceptable vs. requires action.
* Added check 7 to `validate_orchestration_contract`: Class C tools not in
  any profile and not in `_INTENTIONALLY_PROFILE_FREE` emit WARN. All current
  Class C tools are intentionally profile-free (require explicit user approval).
* Fixed `import re` missing at module level in server.py (required by the
  `_STRIP_STRINGS_RE` constant).
* Documented subprocess side effects in `build_ownership_map()` docstring
  and updated `ORCHESTRATION_CONTRACT.md §3` side effects table for
  `build_repo_context`.
* Tool count: 75 → 76.

## 1.8.0 - 2026-05-29

* Completed remaining v1.6.0 items — `generated/architecture/` artifacts:
* Added `review_engine/generated_artifacts.py` with two builders:
  * `build_rich_architecture_map()` — writes `generated/architecture/architecture_map.json`
    (schema `architecture_map.v1`): per-file role, public_symbols, last_review_timestamp,
    hub_score (from callgraph importers).
  * `build_ownership_map()` — writes `generated/architecture/ownership_map.json`
    (schema `ownership_map.v1`): per-file author (most frequent committer),
    change_frequency (commit count), last_modified (ISO timestamp).
    Scans last 200 commits via one `git log` call.
* Extended `build_repo_context` (Class C) to call both builders after the
  callgraph build. Output now reports both generated files with schemas.
* Updated `docs/RUNTIME_CONTRACT.md` — added Generated artifacts section
  under Context model.
* All v1.6.0 ROADMAP items now marked `[x]`.

## 1.7.0 - 2026-05-28

* Added `CRITICAL` severity level to `review_engine/severity_engine.py` —
  placed above `RISK` in `SEVERITY_ORDER`; `has_blocking_findings` updated to
  include CRITICAL.
* Added `reviews/contracts/risk-review.md` — defines the `risk` review mode:
  covers approval gate gaps, undeclared side effects, contract staleness, and
  cross-repo boundary drift. Severity labels: CRITICAL, RISK, WARNING, NOTE.
* Added `reviews/skills/security-review.md` — file-type-aware security pattern
  guide injected into security and risk mode prompts. Covers Python, shell,
  JSON, and MCP tool definition patterns.
* Added `_detect_security_patterns()` internal helper — grep-based pre-scan
  for 11 Python and 3 shell dangerous patterns (os.system, eval, exec,
  shell=True, pickle, hardcoded secrets, curl|bash, etc.). Returns
  `[SEVERITY] file:line\ndescription` blocks, no API call.
* Added `route_file_for_mode()` to `review_engine/review_router.py` —
  overrides skill selection to inject `security-review.md` for security and
  risk modes, regardless of file type.
* Added `risk_review_file` MCP tool (Class A) — targeted risk pass with
  declared mode (`security`, `risk`, `architecture`). Runs pre-scan, injects
  results into model context, calls API under the matching contract, saves to
  review memory.
* Added `risk_review_diff` MCP tool (Class A) — risk pass over all changed
  files in working tree or staging area, delegates per file to `risk_review_file`.
* Updated `scripts/generate_tool_contracts.py`: added metadata for
  `risk_review_file` and `risk_review_diff`.
* Regenerated `docs/tool_contracts.json` — 75 tools.
* Tool count: 73 → 75.

## 1.6.0 - 2026-05-28

* Activated `_try_merge_repo_signal_packs()` in `review_engine/callgraph_builder.py`:
  reads from `.repo-signal/exports/` (repo-signal v1.1.0 location), handles
  `callgraph.v1` (`source/target` → `from/to` conversion), `symbol_index.v1`
  (flat list → per-file group map), `repo_summary.v1`, and `risk_map.v1` (new).
  Hub files refreshed from merged importers. No-op when exports directory absent.
* Added `generated/` directory structure: `symbols/`, `callgraphs/`,
  `architecture/` with `.gitkeep` files; `generated/.gitignore` excludes JSON
  snapshots from version control.
* Added `export_symbol_index` MCP tool (Class C) — writes in-memory callgraph
  symbol map to `generated/symbols/symbol_index.json`; requires
  `build_repo_context` to have run first.
* Added `repo_signal_status` MCP tool (Class A) — reports presence, schema,
  and age of each `.repo-signal/exports/` pack; reports last merge status from
  `review_engine/context/callgraph.json`.
* Updated `scripts/generate_tool_contracts.py`: added metadata for all 23
  tools added since v1.0.0 (review engine, architecture memory, semantic
  memory, orchestration contract, and new v1.6.0 tools).
* Regenerated `docs/tool_contracts.json` — now covers all 73 tools.
* Tool count: 71 → 73.

## 1.4.0 - 2026-05-28

* Added `semantic_memory/` module with `SemanticMemory` class:
  `store(key, content, tags)`, `get(key)`, `search(query, max)`,
  `search_for_file(file_path, max)`, `list_all()`, `format_context_block()`,
  `delete(key)`. Storage: `semantic_memory/store.json`.
* Added 5 MCP tools (Class A/C) for semantic memory:
  * `store_semantic_memory` — Class C, writes to store.json
  * `search_semantic_memory` — Class A, keyword search with ranked results
  * `get_semantic_memory` — Class A, exact-key retrieval
  * `list_semantic_memory` — Class A, full index with previews
  * `bootstrap_semantic_memory` — Class C, ingests README, ROADMAP,
    RUNTIME_CONTRACT.md, ORCHESTRATION_CONTRACT.md, TOOL_SAFETY.md;
    idempotent (skips unchanged docs)
* Integrated semantic memory into `review_file` context assembly at priority 0
  (above ADRs at priority 1) via `SemanticMemory.format_context_block()`.
  Injected as `semantic_section` in single-pass mode user prompt.
* Updated `docs/ORCHESTRATION_CONTRACT.md` §3 side-effects table:
  `store_semantic_memory` and `bootstrap_semantic_memory` declared.
* Tool count: 66 → 71.

## 1.3.0 - 2026-05-28

* Added `docs/ORCHESTRATION_CONTRACT.md` — formal caller boundary contract with
  7 sections: invocation contract (approval gate model), return contract
  (severity vocabulary, output structure), side effect contract (declared
  persistent side effects table), context flow diagram (priority order:
  ADRs > past_context > cross_file_ctx), cross-repo contracts (mq-agent,
  repo-signal, mq-hal, mq-image-analyze), profile access model, and 7
  always-true guarantees.
* Added `validate_orchestration_contract` MCP tool — 12 deterministic checks:
  contract freshness, profile recommended_tools registration, per-profile max
  safety class enforcement, write:true → Class C, Class D → subprocess:true,
  error return prefix consistency. Returns [PASS]/[FAIL]/[WARN] lines. Class A.
* Fixed profile violations found by the new tool: removed `hal_repo_report`
  (Class D) from `claude-desktop`, `mq-agent`, `openai-bridge`; removed
  `validate_project` (Class D) from `codex`, `repo-only`; removed
  `update_repo_file` from `repo-only` (Class C, now matches contract A/C).
* Updated `docs/ORCHESTRATION_CONTRACT.md` profile max-class table: `repo-only`
  A/C (needs update_repo_file), `claude-desktop` A/B (needs repo-signal).
* Standardised error return prefixes: `review_file deep mode failed` →
  `review_file failed (deep mode)`, `review_file API call failed` →
  `review_file failed (API call)`, `review_diff: git diff failed` →
  `review_diff failed (git diff)`.
* Tool count: 65 → 66.

## 1.2.0 - 2026-05-28

* Added `architecture_memory/` directory with 8 seed entries across four
  categories: `decisions/` (ADR-001–005), `rejected/` (REJ-001),
  `boundaries/` (BND-001–002), `philosophy/` (PHI-001–002). Covers path
  resolvers, no-auto-commit, safety classes, review contracts, secret handling,
  cognition ownership, execution vs orchestration, determinism, and context
  quality.
* Added `review_engine/architecture_memory.py` — `ArchitectureMemory` class
  with `list_all()`, `get()`, `relevant_for()`, `format_context_block()`, and
  `record()`. Area keyword matching injects relevant ADRs into reviews;
  philosophy entries match all files.
* Added `list_architecture_decisions` MCP tool — lists all architecture memory
  entries with ID, status, category, and title (Class A).
* Added `get_architecture_decision` MCP tool — returns full entry text by ID
  (Class A).
* Added `record_architecture_decision` MCP tool — writes a new ADR to
  `architecture_memory/` with YAML frontmatter (Class C, does not commit).
* Added `review_engine/convention_extractor.py` — `ConventionExtractor` runs a
  single model call to extract generalizable coding conventions from review
  findings. Deduplicates against existing convention titles.
* Added `extract_coding_conventions` MCP tool — loads last review from
  ReviewMemory, extracts conventions, saves each to `architecture_memory/decisions/`
  with `status: convention`. Conventions inject into future reviews via the
  ADR context mechanism at priority 1 (Class C).
* ADR injection in `review_file` — up to 3 relevant architecture decisions
  injected at highest priority in `ContextSelector`, before past findings and
  cross-file context.
* Tool count: 64 → 65.

## 1.1.0 - 2026-05-27

* Added `review_runtime_contract` MCP tool — structural + AI pass that verifies
  `docs/RUNTIME_CONTRACT.md` claims against actual server state (path resolvers,
  no-auto-commit, `_redacted_env`, tool count, safety class breakdown).
* Extended `detect_architecture_drift` with checks 8–10: RUNTIME_CONTRACT.md
  existence (RISK), freshness relative to server.py (NOTE/WARNING), and reference
  document existence for all docs listed in the contract.
* Added `list_architecture_docs` MCP tool — inventory of `docs/architecture/`
  with freshness status relative to server.py mtime.
* Added `review_architecture_doc` MCP tool — applies the architecture review
  contract to a named doc with injected runtime state.
* Added `review_engine/callgraph_builder.py` — Python AST cross-file import
  graph. Outputs `review_engine/context/callgraph.json` (imports, importers,
  hub_files, symbols, edges). Wired into `build_repo_context` and `review_file`.
* Added `_build_rich_cross_file_context()` — replaces bare file names with
  architecture role, top public symbols, and last review summary for every related
  file. Files are no longer reviewed in isolation.
* Added `review_engine/context_selector.py` — `ContextSelector` enforces a
  12 000-char budget on injected context. Past findings (priority 2) are preferred
  over cross-file context (priority 3) when budget is tight.
* Added `review_engine/callgraph_builder._try_merge_repo_signal_packs()` — hook
  that merges repo-signal intelligence packs when available. No-op until
  repo-signal writes packs to disk.
* Added golden reviews for `.md` (SYSTEM_OVERVIEW.md) and `.json`
  (tool_contracts.json) file types under `reviews/golden/`.
* Updated `docs/RUNTIME_CONTRACT.md` — authoritative identity and execution
  contract for the runtime.
* Completed Review Engine Phases 2, 3 (remaining items), and 4.

## 1.0.0 - 2026-05-26

* Added `docs/stability.json` and `docs/stability.md` as the v1 stable
  local MCP platform baseline.
* Added `scripts/check-stability.py` and wired it into `scripts/validate.sh`,
  `scripts/release-check.sh`, and GitHub Actions.
* Added `mq-mcp stability show` and `mq-mcp stability validate`.
* Documented stable startup, metadata, profiles, safety boundaries, validation,
  install flow, troubleshooting, example workflows, GitHub Pages, and release
  evidence.
* Updated version surfaces to `1.0.0`.

## 0.8.0 - 2026-05-26

* Added versioned MCP profile templates under `profiles/` for Claude Desktop,
  Codex, mq-agent, OpenAI bridge, local macOS, repo-only, read-only, and
  developer workflows.
* Added `mq-mcp profiles list`, `profiles show`, `profiles path`, and
  `profiles validate`.
* Added `scripts/check-profiles.py` and wired it into `scripts/validate.sh`.
* Reworked `docs/profiles.md` around choosing the smallest safe profile.
* Updated client and install docs to point at validated profile templates.
* Added tests for profile template contracts and CLI profile discovery.

## 0.7.0 - 2026-05-26

* Added observability endpoints: `/health`, `/tool-count`, `/server-info`,
  and `/diagnostics`.
* Added optional request logging via `MQ_MCP_REQUEST_LOG=1` with no secret
  values in logs.
* Added `mq-mcp health`, `mq-mcp info`, `mq-mcp report`, and
  `mq-mcp bundle` commands.
* Added redacted diagnostics output for local environment and repository
  state.
* Added optional validation capture in `mq-mcp report --validate` and
  `mq-mcp bundle --validate`.
* Added tests for observability JSON and secret redaction.

## 0.6.0 - 2026-05-26

* Added packaged local `mq-mcp` CLI with `doctor`, `serve`, `validate`,
  `tools`, `config path`, and `version` commands.
* Added `scripts/install.sh`, `scripts/upgrade.sh`, and
  `scripts/uninstall.sh` for repeatable local macOS setup and cleanup.
* Added optional zsh completion at `completions/_mq-mcp`.
* Added CLI tests for version, doctor JSON, and config path behavior.
* Updated install, upgrade, README, and GitHub Pages docs for the v0.6.0
  local install flow.
* Documented mqlaunch integration flow as part of the hardened local stack.

## 0.4.0 - 2026-05-26

* Added `scripts/generate_tool_contracts.py` — generates
  `docs/tool_contracts.json` from server.py introspection and a static
  metadata mapping (class, resolver, write, subprocess, side_effects).
* Added `docs/tool_contracts.json` — machine-readable tool contract file
  (schema_version: tool-contracts.v1) covering all 50 tools. Consumable
  by mq-agent and other clients without importing server.py.
* Added `scripts/check-tool-contracts.sh` — CI check that verifies every
  `@mcp.tool` in server.py has a matching entry in tool_contracts.json.
  Fails if any tool is missing or if the JSON is stale.
* Wired `check-tool-contracts.sh` into `scripts/validate.sh`.
* Added two steps to `.github/workflows/validate.yml`: tool contract check
  and a drift check (regenerates JSON and asserts git diff is clean).
* Updated ROADMAP: v0.4.0 scope done, all definition-of-done items checked.

## 0.3.1 - 2026-05-26

* Fixed stale tool count in README Proof section and Demo section:
  "19 tools" updated to "50 tools".
* Fixed stale tool count in `docs/index.html` meta description:
  "13 sandboxed tools" updated to "50 sandboxed tools".
* Refactored Bridget image selection: `choose_bridget_image()` with
  `_last_bridget_image` tracking — avoids repeating the same image
  twice in a row when multiple images are available.
* Simplified `BRIDGET_ASSET_GLOB` from multi-pattern list to single
  `"bridget*.jpg"` — non-Bridget and jpeg files excluded.
* Added five new Bridget local lines.
* Fixed `scripts/generate_screenshots.py` to discover Bridget images
  via glob instead of hardcoded filenames.
* Added tests: `test_find_bridget_images_uses_bridget_jpg_glob`,
  `test_choose_bridget_image_does_not_repeat_when_possible`.
* GitHub Actions green on `main`. All 36 tests pass.
  `validate.sh` and `release-check.sh` pass locally.

## 0.3.0 - 2026-05-25

* Added stable launcher command and documented MCP server profiles.
* Added setup examples for common MCP clients
  (Claude Desktop, Codex, mq-agent).
* Added complete troubleshooting page at `docs/troubleshooting.md`.
* Added example workflows and upgrade instructions at
  `docs/upgrade.md`.
* Made tool documentation easier to follow across
  `docs/TOOL_SAFETY.md` and `docs/TOOL_INVENTORY.md`.
* Made validation flow repeatable via `scripts/validate.sh` and
  `scripts/release-check.sh`.

## 0.2.3 - 2026-05-24

* Bridget face lines now dynamically generated via `mq-image-analyze`
  when available.
* Parallelized mq-image analysis with chafa rendering — lower latency
  on Bridget face trigger.
* Fixed Bridget face output routing to `/dev/tty` so it survives
  piped contexts.
* Added Claude Code subagents: `mq-project-context`,
  `mcp-tool-safety-reviewer`, `mcp-release-validator`.

## 0.2.2 - 2026-05-23

* Synced tool count to 19 across README, demo.md, and TOOL_SAFETY.md
  (README said "18", demo.md showed a stale 14-tool list).
* Fixed Python version requirement in docs/install.md from
  "3.14 or later" to ">=3.11".
* Updated demo.md tool list to include all 19 current MCP tools.
* Added Proof section to README.
* Added `scripts/release-check.sh` — pre-release gate covering shell
  syntax, Python compile, validate.sh, tests, version sync, and
  stale tool count detection.
* Added `.github/workflows/docs-consistency.yml` — CI checks for
  version sync, stale tool counts, and Python version accuracy in
  docs.
* Added bridge tool discovery smoke check for Bridget/MCP tool
  visibility.
* Added integration smoke check for mq-hal and repo-signal MCP tool
  wiring.
* Removed Bridget text face asset; Bridget face output now uses image
  assets only when available.

## 0.2.1 - 2026-05-18

* Added Bridget face identity asset.
* Added face trigger to `bridge.py` — prompts like "hur ser du ut",
  "visa dig", "who are you" show the face locally with zero API cost.
* Added Bridget face smoke-check to `scripts/validate.sh`.
* Synced `pyproject.toml` version to `0.2.1` and fixed description
  from placeholder.
* Added `resolve_allowed_local_file()` to `server.py` —
  `analyze_guitar_pro`, `open_in_app`, and `edit_image` now accept
  repo-relative or absolute paths, gated by `MQ_MCP_ALLOWED_PATHS`.
* Remaining 10 tools continue to use `resolve_repo_file()` —
  fully repo-scoped.
* Documented `MQ_MCP_ALLOWED_PATHS` in `mq-mcp/.env.example` and
  `docs/security.md`.
* Updated `docs/index.html` GitHub Pages landing page.
* Updated ROADMAP to mark v0.2.1 done.

## 0.2.0 - 2026-05-13

* Added documented MCP safety policy in `docs/security.md`.
* Added safety tests for repo-scoped file access and blocked paths.
* Added CI validation for shell syntax, Python compilation, project
  validation, and tests.
* Restricted `analyze_csv` to repository-root-safe paths.
* Clarified MCP tool scope in documentation.
* Cleaned up install guide references and replaced PDF install guide
  with Markdown documentation.
* Improved README with security policy and validation guidance.

## 0.1.3 - 2026-05-13

* Added GitHub Actions validation workflow.
* Added MCP server safety tests covering path escapes, blocklists, and edge cases.
* Added Markdown installation guide at `docs/install.md`.
* Replaced PDF installation guide with Markdown documentation.
* Made OpenAI client lazy so `bridge.py --tools` works without `OPENAI_API_KEY`.
* Updated README test and install guide references.

## 0.1.2 - 2026-05-13

* Added local validation flow via `scripts/validate.sh`.
* Added documented MCP tool inventory in README.
* Added bridge-driven project validation path.
* Added repo-aware MCP tools and safe file update support.
* Improved README with validation instructions.
* Updated roadmap to reflect completed documentation and validation work.

## 0.1.0 - 2026-05-12

* Initial repository setup.
* Added README baseline.
* Added MCP installation guide.
* Added docs folder and GitHub Pages landing page.
* Added issue templates and public readiness structure.
