# mq-mcp Roadmap

mq-mcp is a **local deterministic AI execution runtime for engineering workflows**.

The real strategic category is **local engineering cognition runtime** — not
"MCP server" or "tool collection". The distinction matters: a tool collection
grows by adding tools. An engineering cognition runtime grows by improving the
quality of context, structure, and symbolic understanding it brings to every
tool call.

It is not a chatbot, agent framework, or autonomous system. It exposes a
controlled, documented, and testable MCP surface where every tool has a declared
safety class, path boundary, and predictable output shape.

The goal is not to create an unrestricted local automation server.

The goal is to create a system that is:

* self-describing — the runtime can explain its own boundaries
* verifiable — contracts are enforced and drift is detected
* self-reflective — the runtime can review and diagnose itself
* deterministic — same inputs, same output structure, always
* symbolically aware — the runtime understands structure, not just content

**The highest-leverage improvement at any phase is context quality, not more
features.** All real quality gains come from giving the model better structured
knowledge of the system it is reasoning about.

Authoritative identity contract: `docs/RUNTIME_CONTRACT.md`

---

## Current status

Current project phase:

```text
Released:  v2.5.1  CLI install and CodeGraph daemon status fixes (2026-12-30)
Now:       approved PR merge is released here but disabled by default
Next:      verify the pair with mq-agent v1.43.0, which has the matching
           broker, before enabling merges
Later:     ADR-007 preconditions 2-4, CG-2.2+ timeline, Keychain locked at
           service start
```

Active backlog summary:

```text
Size:      small; approved PR merge is implemented and released (v2.5.0)
Now:       nothing in progress
Next:      verify paired approval authority before enabling merge execution
Done:      github_merge_preflight / github_merge_approved (v2.5.0), repo-context evidence hardening (ADR-008), Bridget v2 Phases 0-7,
           mq_stack_cockpit (v2.3.0)
Deferred:  old tool examples/error model, Review TUI, CG-2.2+ timeline,
           autonomous loops, cloud memory, generic memory engine,
           CodeGraph-as-producer, promotion scoring/merge logic
```

Later — Keychain locked or unavailable at service start: the server reads the
OpenAI key once at startup (`review_engine/openai_credential.py`). If Keychain
is locked or unavailable at that moment, it holds an empty key until it is
restarted. A failed first lookup must not leave the server without a key for
good: retry the lookup when a tool needs the key, instead of holding the
failure.

Roadmap reading rule:

* Treat "Current status", "Active backlog summary", and the final Bridget v2
  section as the active planning surface.
* Treat completed release sections as historical evidence, not open backlog.
* Treat items explicitly marked `deferred`, `Later`, or listed under
  "Explicitly deferred" as non-blocking unless a new task reactivates them.

Version labels below describe historical milestones. A capability is not a
separate release merely because an earlier roadmap assigned it a version.
`VERSION`, `CHANGELOG.md`, and the latest Git tag remain authoritative for what
has actually been released.

Completed foundation:

* local MCP server with 146 tools across safety classes A–D and review engine tools
* OpenAI/MCP bridge
* repo-scoped file tools with path boundary enforcement
* system resource tools
* git tools
* shell/subprocess safety boundaries
* explicit filesystem allowlist
* Bridget identity asset
* validation and release-check scripts
* docs and GitHub Pages
* tool safety documentation and tool inventory sync
* tool contract JSON and safety metadata (`docs/tool_contracts.json`)
* mq-agent and mqlaunch integration docs
* packaged `mq-mcp` CLI
* install, upgrade, and uninstall scripts
* health, info, report, and troubleshooting bundle commands
* redacted observability endpoints
* validated MCP profile templates for common clients and workflows
* review engine: contracts, skills, severity engine, review memory, multi-pass
  reviewer, drift detector, `review_diff`, `review_repo`
* architecture memory: ADRs, boundaries, rejected patterns, philosophy, coding
  convention extraction
* orchestration boundary contract with mq-agent/profile validation
* `docs/RUNTIME_CONTRACT.md` — authoritative identity and execution contract
* `docs/ORCHESTRATION_CONTRACT.md` — authoritative orchestration boundary contract

---

## CG-2 — Context Arc v2 (git history the static graph cannot provide)

CodeGraph (`.codegraph/codegraph.db`) is purely structural — files / nodes /
edges, current state only, no git history. CG-2 owns the temporal dimension,
derived from git and joined read-only into the graph.

* **CG-2.1 — co-change** (done): `bridget --co-change <file>` — which files
  historically change together, confidence-scored from `git log`, optionally
  enriched read-only from the graph.
* **CG-2.2 — graph snapshots + diff** (done): `bridget --snapshot [repo]`
  persists a `graph-snapshot.v1` (totals + per-file symbol counts / content
  hashes, pinned to the current commit) under `~/.mq/graph-snapshots/`;
  `bridget --graph-diff [repo]` reports files/symbols added/removed/changed
  between two snapshots. Snapshots are the genuine MQ-owned artifact — the static
  DB cannot reconstruct historical structure.
* **CG-2.2+ — timeline** (deferred): a thin view over the snapshot series.

### Producer boundary (locked)

CG-2 reaches mqobsidian's cross-producer memory engine as an **evidence source**,
never as a producer:

```text
Bridget/CG-2  = evidence source (derives co-change; exposes a stable run_id
                and machine-readable `--json`; writes nothing to mqobsidian)
mq-agent      = the producer that emits memory-observation.v1 co-change records
                (producer: mq-agent, evidence:[{source:"bridget/cg-2",
                reference:<cochange-run-id>}])
mqobsidian    = scores, promotes, audits (sole owner of memory-score.v1 /
                promotion-event.v1)
```

Only MQ-owned components produce `memory-observation.v1`. The mq-agent emitter and
the mqobsidian validation/scoring of the (currently fixture-only)
`cochange-cluster-core` are explicit follow-ons in those repos.

---

## Ecosystem position

```text
mq-agent          — orchestration layer (consumes mq-mcp as runtime)
mq-mcp            — deterministic execution runtime  ← this repo
repo-signal       — repository intelligence (read-only analysis)
mq-hal            — operator interface layer
mq-image-analyze  — vision layer (invoked as a tool)
atlas-one         — prompt and interaction layer
macos-scripts     — human terminal UX and launch surface
```

This layering is not aspirational — it is enforced by the architecture.
mq-mcp executes. mq-agent orchestrates. The boundary must not blur.

### Cross-repo responsibility contract

mq-mcp owns the central cognition runtime:

* review engine and review contracts
* semantic retrieval and review memory
* repo context selection for reviews
* architecture memory and architecture drift detection
* MCP runtime and safety metadata
* multi-pass review and risk analysis

mq-mcp must not absorb heavy UI, duplicated repository indexing, repo metrics
dashboards, or workflow automation logic. Those belong to mq-agent,
repo-signal, macos-scripts and mq-hal.

### Completed — Ollama-backed learn extraction hardening

Goal:

Use Ollama only as an optional local provider for deterministic learn pattern
extraction. mq-mcp remains the source of truth for contracts, validation, safety
classes, review logic, and memory storage.

Completed scope:

* validate learn extraction records before storage
* default extraction to dry-run/read-only behavior
* require explicit approval for storage
* reject prompt-injection text inside reviewed content as instructions
* handle missing Ollama or missing `mq-learn` model as an optional-provider
  error

Validation:

* Ollama prompts wrap review findings as untrusted data and force
  `should_store=false`
* learn extraction coerces provider storage requests back to read-only
* structured model output is rejected when summary/action fields contain
  prompt-injection text
* prompt-injection text remains allowed as quoted evidence from reviewed
  content

Non-goals:

* no autonomous learning
* no repo mutation from Ollama output
* no command execution from Ollama output
* no final risk scoring by Ollama
* no replacement of mq-mcp review logic

---

## System feedback loops

The most valuable loop in the system:

```text
Better contracts
→ better review
→ better self-understanding
→ better runtime stability
→ better contracts
```

The self-review loop:

```text
mq-mcp reviews itself
→ finds drift
→ improves contracts
→ improves next review
```

When this loop is closed, the runtime acquires:

* self-diagnostics
* architectural immune response
* adaptive stabilization

The permanent design tension:

```text
More AI flexibility → more emergent behavior → more contracts needed → less flexibility
```

This is not a problem to solve. It is a tension to design.

---

## Release map

| Version | Theme                                       | Status                               |
| ------- | ------------------------------------------- | ------------------------------------ |
| v0.1.0  | Public baseline                             | Done          |
| v0.1.1  | Documentation cleanup                       | Done          |
| v0.1.2  | Local validation flow                       | Done          |
| v0.2.0  | Safer MCP server structure                  | Done          |
| v0.2.1  | Bridget identity + repo metadata sync       | Done          |
| v0.2.2  | Docs sync + tool inventory + CI credibility | Done          |
| v0.2.3  | AI tooling integration                      | Done          |
| v0.3.0  | Usable macOS MCP toolkit                    | Done / verify |
| v0.3.1  | CI, release and validation hardening        | Done          |
| v0.4.0  | Tool contract and safety map v2             | Done          |
| v0.5.0  | mq-agent and mqlaunch integration hardening | Done          |
| v0.6.0  | Packaged local install flow                 | Done          |
| v0.7.0  | Local bridge observability                  | Done          |
| v0.8.0  | Profile templates and client setup polish   | Done          |
| v1.0.0  | Stable local MCP platform                   | Done          |
| v1.1.0  | Runtime self-inspection                     | Done          |
| v1.2.0  | Architecture memory                         | Done          |
| v1.3.0  | Orchestration boundary formalization        | Done          |
| v1.4.0  | Semantic memory layer                       | Done          |
| v1.5.0  | Risk analysis layer (shipped as v1.7.0)     | Done          |
| v1.6.0  | Generated artifacts + repo-signal merge     | Done          |
| v1.9.0  | Semantic hygiene + orchestration boundary   | Done          |
| v1.10.0 | Learning Contract Layer                     | Done          |
| v1.11.0 | Ollama-backed learn extraction hardening    | Done          |
| v2.0.0  | Release Gate v2 + deterministic readiness   | Done          |
| v2.1.0  | Bridget Runtime and Evidence Integrity      | Done                                 |
| v2.2.0  | Evidence, contracts and learn hardening     | Done                                 |
| v2.3.0  | Stack cockpit and Bridget operator surface  | Done                                 |
| v2.3.1  | Bridget usage evidence you can trust        | Done                                 |
| v2.4.0  | Diff review and Bridget shortcuts           | Done                                 |
| v2.4.1  | Bridget error handling and --chat fixes     | Done                                 |
| v2.4.2  | AppleScript injection and HTTP error fixes  | Done                                 |
| v2.5.0  | Approved PR merge, Bridget CodeGraph fixes  | Done                                 |
| v2.5.1  | CLI install and CodeGraph daemon status     | Done                                 |
| v1.12.0 | Repo-context evidence hardening             | Done; shipped in v2.2.0 (ADR-008)    |

---

## Bridget interactive session foundation (done)

Planned as v2.1.0 and shipped inside `v2.0.2`. The `v2.1.0` that was eventually
released is a different, larger package — see the release table above and
`CHANGELOG.md`.

> **Scope split (as shipped):**
>
> * **Phase 1 = bugfix** — the multi-round tool loop. Shipped as its own PR
>   (#30), ahead of the REPL work.
> * **Phase 2–5 = feature work** — REPL mode, context management, persistence,
>   docs.
> * **`--chat` did NOT become the default in this release.** One-shot behavior
>   stays the default for scripts, aliases, launchers, and automation.

Shipped as: Phase 0 #27, Phase 1 #30, Phase 2 #29, Phase 3 #34, Phase 4 #36,
Phase 5 #37. README `--chat` documentation landed in #33.

Goal:

Make Bridget capable of multi-round tool execution and interactive sessions
without breaking its current role as a thin bridge. Bridget may keep a live
prompt session, but it must not become the orchestrator. Planning, retries,
workflow state, and policy ownership stay in `mq-agent` and `mq-mcp`.

Core principle:

```text
Bridget may hold conversational context.
Bridget must not own workflow orchestration.
```

Target file: `bridge.py`.

### Phase 0 — Bridge execution refactor (done)

Prepare `bridge.py` so multi-round execution and REPL mode can be added without
turning the file into a fragile monolith.

* [x] Extract `build_system_content(...)`
* [x] Extract `discover_tools(...)`
* [x] Extract `run_turn(...)`
* [x] Extract `execute_tool_calls(...)`
* [x] Extract `print_response(...)`
* [x] Keep approval gate behavior unchanged
* [x] Keep voice, spinner, workflow, goto-repo, and face-trigger behavior unchanged
* [x] Add small regression tests or smoke checks for existing one-shot behavior

### Phase 1 — Multi-round tool loop (bugfix — own PR, done)

Fix the current single-round tool limitation so DO MODE can actually perform
multi-step execution. Today the follow-up/final model call does not consistently
pass `tools=...`, so chained tool calls are effectively impossible — DO MODE
promises multi-step but delivers one tool round plus a final answer.

* [x] Replace the fixed first-response/final-response pattern with a bounded loop
* [x] Use `while assistant_message.tool_calls:`
* [x] Pass `tools=openai_tools` in every model call
* [x] Add `MAX_TOOL_ROUNDS = 10`; stop with a clear error if exceeded
* [x] In `--do` mode use `tool_choice="required"` only on the first round
* [x] Use `tool_choice="auto"` after the first round so the model can finish
* [x] Collect `called_tools` across all rounds
* [x] Preserve per-command approval for Class C/D style actions
* [x] Ensure `shell_exec` still requires `--do` and explicit approval

Definition of done: one prompt can trigger several sequential tool calls; DO MODE
can perform a multi-step shell task; every shell command still passes approval;
the loop cannot run forever; existing one-shot behavior still works.

### Phase 2 — REPL mode with `--chat` (feature, done)

Add an explicit interactive Bridget session mode. **Do not make `--chat` the
default.**

* [x] Add `--chat` flag; make the initial prompt optional under `--chat`
* [x] Keep one `ClientSession` open for the whole chat session
* [x] Discover MCP tools once and build system content once at session start
* [x] Keep the system message at `messages[0]`
* [x] Per turn: read input → append user message → `run_turn(...)` → print → keep
  `messages` alive
* [x] Exit cleanly on `exit` / `quit` / `q` / Ctrl-D / Ctrl-C
* [x] Spinner per turn; voice optional per turn
* [x] Route intercepts still work per turn (face trigger, goto-repo, voice, workflow handoff)
* [x] Use `/dev/tty` for REPL input if launcher stdout is captured
* [x] Verify `scripts/bridget` passes `--chat` through correctly

### Phase 3 — Context window management (feature, done)

Prevent long REPL sessions from poisoning or overflowing the model context.

* [x] Rough token estimate via `len(chars) / 4`
* [x] Add `BRIDGET_CONTEXT_BUDGET` with sane per-model default
* [x] Never drop `messages[0]`; keep system + latest N turns + latest important tool results
* [x] Drop or summarize middle history when budget is exceeded
* [x] Add `MAX_MESSAGES`, `MAX_TOOL_OUTPUT_CHARS`; truncate oversized tool output
* [x] Optional: compress dropped turns under `## Earlier in this Bridget session`

Design rule: REPL history is temporary; `BridgetContext` remains summary-based.

### Phase 4 — Persistence integration (feature, done)

Record once per REPL session at exit — not once per turn — so short interactive
sessions do not pollute the five-session rolling memory window.

* [x] Call `ctx.record()` once when the REPL exits
* [x] Store: last answer summary, last user prompt, turn count, duration, called
  tools across all turns, `do_mode`, `chat_mode`
* [x] Do not store the full transcript
* [x] `--continue` reads the previous REPL session summary correctly
* [x] `--history` shows REPL sessions with turn count

### Phase 5 — Docs, skills, and validation (feature, done)

* [x] Update `usage()`, `README.md`, `docs/demo.md`
* [x] Update `docs/bridget-voice.md` if voice behavior changes in REPL
* [x] Update `docs/orchestration-boundary.md`
* [x] Update `skills/bridget-bridge-maintainer/SKILL.md`
* [x] Add REPL smoke check to `scripts/validate.sh`
* [x] Add CHANGELOG entry

Non-goals:

* no `--chat` default in this release
* no orchestration state, workflow retries, or tool-policy bypass in Bridget
* no persisted full REPL transcripts by default
* no unbounded tool loops or unbounded tool output in message history

Future decision, still open: whether bare `bridget` should open interactive
mode with `bridget -1 "prompt"` for one-shot. Decide only after `--chat` proves
stable in real use.

---

## Completed: v2.0.0 — Release Gate v2 + deterministic readiness

Goal:

Make mq-mcp the deterministic release validator for the MQ stack. Release Gate
v2 should be a contract with stable inputs, predictable output shape and clear
blocker/warning classification, not a loose release checklist.

Release Gate v2 must answer:

```text
Can this repo be released safely right now?
Why / why not?
What blocks release?
What should be fixed first?
```

Planned scope:

* [x] Add `docs/RELEASE_GATE_V2.md` as the authoritative gate contract
* [x] Add `contracts/release_gate_v2.schema.json`
* [x] Add `mq-mcp release-gate run --repo . --target <version>`
* [x] Return stable JSON with `status`, `score`, `blockers`, `warnings` and
  `next_actions`
* [x] Add human-readable release status output for mq-agent/operator workflows
* [x] Validate tests, docs, contracts, safety classes, versioning and release
  notes
* [x] Validate lint/type and repo quality
* [x] Validate repo-signal readiness exports
* [x] Validate perception artifacts
* [x] Add read-only perception review support for mq-image-analyze output
* [x] Add perception contract checks for normalized screenshot/OCR/diagram
  payloads
* [x] Add schema tests and blocker/warning classification tests
* [x] Add contract drift tests and unsafe command detection tests

Boundary:

```text
mq-agent orchestrates workflows.
mq-mcp validates release readiness deterministically.
mq-image-analyze performs visual extraction.
repo-signal provides repo intelligence exports.
```

Non-goals:

* no browser UI ownership
* no mq-agent workflow orchestration logic inside mq-mcp
* no visual OCR or screenshot analysis logic inside mq-mcp
* no autonomous fix branches or repo mutation

---

## Partial: mq-learn integration (core shipped through v2.2.0)

Current implementation note:

* the Modelfile, schema, validation, dry-run extraction, review-to-learn MCP
  tools, repo-context loading, and tests already exist
* the implementation is intentionally consolidated in `learn_engine.py` rather
  than the originally proposed `learn_engine/` package
* the proposed `mq-mcp learn ...` CLI surface was not adopted; the documented
  MCP tools are the authoritative public surface
* live refusal behavior and deterministic empty-evidence normalization are
  verified; repo-context evidence hardening remains separate follow-up work

### Goal

Göra `mq-learn` mer värdefull genom att flytta implementationen till rätt plats i
stacken och koppla den korrekt till review-pipeline, repo-kontext och Obsidian.

`mq-learn:latest` bygger sedan v2.2.0 på `qwen3.5:9b` + custom Modelfile/systemprompt.
Den är byggd för att omvandla review findings till strukturerade learning records
i JSON. Den ska inte svara på fria frågor — bara göra detta:

```text
mq-mcp review finding → mq-learn → valid JSON learning record
```

### Ansvarsfördelning i stacken

```text
mq-mcp       → äger learn engine, schema, validering, review→learn pipeline
mq-agent     → använder mq-learn via adapter/commands (Fas 5 — eget ROADMAP)
mqobsidian   → visar/sparar godkända learn records (Fas 4)
mqlaunch     → tunn meny/entrypoint (Fas 6 — mqlaunch ROADMAP)
repo-signal  → skickar repo-status som input till mq-mcp
```

---

### Fas 0 — Fixa Modelfile-kontraktet

Göra `mq-learn` striktare så den slutar hallucinera repo-filer, versioner och
GitHub-issues.

**Filer att lägga till / uppdatera**

```text
mq-mcp/
  models/
    ollama/
      Modelfile.mq-learn
  docs/
    LEARN_OLLAMA.md
    LEARN_CONTRACT.md
  schemas/
    learn_extraction.schema.json
```

**Ändringar i Modelfile**

* `"should_store": true` → `"should_store": false` som default i JSON-exemplet
* Lägg till hård regel:

```text
If no review finding, repository snapshot, or evidence is provided,
return pattern_type="unknown", evidence=[], confidence="low".
Never infer file names, versions, branches, commits, issues, paths, or tools.
```

**Acceptance criteria**

* [x] Rå `ollama run` är diagnostik, inte kontraktsyta, och används inte av automation
* [x] Provider-svaret är verifierat som JSON med `pattern_type="unknown"`,
  `confidence="low"` och `evidence=[]`

---

### Fas 1 — Gör mq-learn till en riktig extractor

**Filer att lägga till**

```text
mq-mcp/
  learn_engine/
    extractor.py
    validator.py
    prompts.py
  tests/
    test_learn_extractor.py
    test_learn_validator.py
```

**JSON-format**

```json
{
  "pattern_name": "string",
  "pattern_type": "architecture|safety|docs|release|testing|integration|unknown",
  "summary": "string",
  "evidence": ["string"],
  "recommended_action": "string",
  "confidence": "high|medium|low",
  "should_store": false
}
```

**Acceptance criteria**

* [x] Ogiltig JSON stoppas
* [x] Saknad evidence tillåts endast med `confidence=low`
* [x] Modellens `should_store=true` tvingas tillbaka till dry-run
* [x] Inga repo-mutationer från extractorn
* [x] `scripts/validate.sh` passerar

---

### Fas 2 — Koppla mq-learn till mq-mcp review output

Flöde:

```text
review_engine
  ↓
review finding
  ↓
learn_engine.extractor
  ↓
mq-learn via Ollama
  ↓
schema validation
  ↓
dry-run output
  ↓
approved storage
```

**Publik yta**

MCP-verktygen `ollama_learn_status`, `ollama_learn_extract`,
`learn_extract_from_last_review`, `learn_from_review` och `learn_from_diff` är
den publika learn-ytan. En separat `mq-mcp learn ...` CLI byggs inte; den skulle
dubblera kontrakt, säkerhetsmetadata och tester utan ett verifierat behov.

**Acceptance criteria**

* [x] Extraktion är alltid dry-run
* [x] Lagring ligger i separata Class C-flöden med explicit godkännande
* [x] Learning records är JSONL-kompatibla
* [x] `scripts/release-check.sh` passerar
* [x] Den föreslagna CLI-ytan är borttagen permanent; MCP är kontraktsytan

---

## Later: repo-context som kontrollerad evidence (legacy target: v1.12.0)

Minska hallucination genom att alltid ge modellen faktisk repo-kontext.

### Fas 3 — Repo-snapshot som evidence-källa

**Repos:** `mq-mcp` + input från `repo-signal`

**Input-format**

```json
{
  "repo": "mq-mcp",
  "branch": "main",
  "status": "unit tests ongoing",
  "files": [
    "review_engine/multi_pass_reviewer.py",
    "review_engine/severity_engine.py"
  ],
  "finding": "docs/RUNTIME_CONTRACT.md missing"
}
```

**Filer att lägga till**

```text
mq-mcp/
  learn_engine/
    repo_context.py
    evidence_builder.py
```

**Acceptance criteria**

* [x] `mq-learn` svarar inte på repo-frågor utan verifierad `repo_context`
* [x] Den konsoliderade context-buildern hämtar proveniensmärkt repo-kontext
  från `repo-signal` och verifierar att filerna finns inom rätt repo

---

### Fas 4 — Spara godkända learn records i mqobsidian

**Struktur i Obsidian**

```text
~/mqobsidian/
  memory/
    learn/
      patterns/
      reviews/
      contracts/
```

**Exportformat — frontmatter**

```yaml
repo: mq-mcp
pattern_type: architecture
confidence: medium
source: mq-mcp-review
stored_by: mq-learn
approved: true
```

Varje godkänd learning sparas som:

```text
memory/learn/patterns/<pattern_name>.md
```

**Acceptance criteria**

* [x] Obsidian är bara storage/display — exekverar inget (`brain_record_learning` / `brain_promote_learning` skriver markdown, kör inget)
* [x] `mq-mcp` äger valideringen (`validate_learn_record` i `learn_engine.py`)
* [x] Export kräver explicit approve (`brain_record_learning` är Class C, kräver `--approve` via mq-agent)

---

## Completed

### v0.1.0 — Public baseline

* [x] Create repository
* [x] Add README
* [x] Add LICENSE
* [x] Add CHANGELOG
* [x] Add VERSION
* [x] Add ROADMAP
* [x] Add GitHub Pages docs folder
* [x] Add docs/index.html
* [x] Add docs/screenshots/
* [x] Add issue templates
* [x] Add first release

---

### v0.1.1 — Documentation cleanup

Goal:

Make the project understandable from the GitHub front page.

* [x] Fix root README formatting
* [x] Explain what the project is and is not
* [x] Document the repository layout
* [x] Document the local setup flow
* [x] Document how to run the MCP server
* [x] Document how to run the OpenAI/MCP bridge
* [x] Add clear safety notes
* [x] Add basic development checks
* [x] Confirm GitHub Pages link works
* [x] Add terminal output example

---

### v0.1.2 — Local validation flow

Goal:

Make it easy to verify that the local MCP setup works.

* [x] Add a simple validation command
* [x] Add expected output examples
* [x] Add troubleshooting notes for missing `uv`
* [x] Add troubleshooting notes for Python version mismatch
* [x] Add troubleshooting notes for missing OpenAI credentials
* [x] Add troubleshooting notes for MCP server startup failures
* [x] Add a smoke-test script
* [x] Add a release-readiness checklist

---

### v0.2.0 — Safer MCP server structure

Goal:

Make the local MCP server safer and easier to extend.

* [x] Replace hardcoded local paths with config or environment variables
* [x] Add an explicit filesystem allowlist
* [x] Document every exposed MCP tool
* [x] Separate system tools from repo/file tools
* [x] Add safer error handling
* [x] Add tests for path safety
* [x] Add tests for tool output shape
* [x] Add a minimal example config file

---

### v0.2.1 — Bridget identity + repo metadata sync

Goal:

Give the project a recognizable identity and improve repo metadata quality.

* [x] Add Python syntax check workflow
* [x] Add basic test workflow
* [x] Add status badge when CI exists
* [x] Add Bridget face identity asset
* [x] Add Bridget face trigger to `bridge.py`
* [x] Add Bridget smoke-check to `scripts/validate.sh`
* [x] Sync `pyproject.toml` version with `VERSION`
* [x] Migrate unsafe `os.path.normpath` paths in `server.py`
* [x] Update GitHub Pages landing page

---

### v0.2.2 — Docs sync + tool inventory + CI credibility

Goal:

Make the repository trustworthy by removing stale documentation and tool count
drift.

* [x] Sync tool count across README, demo docs and safety docs
* [x] Fix Python version requirement in docs
* [x] Update stale tool list
* [x] Add proof section to README
* [x] Add `scripts/release-check.sh`
* [x] Add docs consistency workflow
* [x] Add tool inventory docs
* [x] Improve CI credibility

---

### v0.2.3 — AI tooling integration

Goal:

Wire in mq-image-analyze and Claude Code subagents for richer local
intelligence.

* [x] Bridget face lines dynamically generated via `mq-image-analyze`
* [x] Parallel mq-image analysis with chafa rendering — lower latency
* [x] Fix Bridget face output routing to `/dev/tty` (survives piped contexts)
* [x] Add Claude Code subagents: `mq-project-context`,
  `mcp-tool-safety-reviewer`, `mcp-release-validator`

---

### v0.3.0 — Usable macOS MCP toolkit

Goal:

Make mq-mcp useful beyond a one-off local experiment.

* [x] Add a stable launcher command
* [x] Add documented MCP server profiles
* [x] Add setup examples for common MCP clients
* [x] Add screenshots for installation and usage
* [x] Add a complete troubleshooting page
* [x] Add example workflows
* [x] Add clear upgrade instructions
* [x] Make tool documentation easier to follow
* [x] Make validation flow repeatable

---

## Completed: v0.3.1 — CI, release and validation hardening

Goal:

Make mq-mcp safe to depend on as the local MCP tool layer for mq-agent,
mqlaunch and future HAL-style workflows.

This release should fix the trust layer before adding more features.

**Scope**

* [x] Fix failing GitHub Actions on `main`
* [x] Ensure `scripts/validate.sh` passes locally
* [x] Ensure `scripts/release-check.sh` passes locally
* [x] Ensure Python syntax checks pass
* [x] Ensure tests pass on supported Python versions
* [x] Ensure docs consistency workflow passes
* [x] Add clear failure output for validation scripts
* [x] Add proof section for current tool count
* [x] Confirm `VERSION`, `pyproject.toml`, README and CHANGELOG are in sync
* [x] Confirm `docs/index.html` reflects the current version
* [x] Confirm `docs/TOOL_SAFETY.md` lists every exposed tool
* [x] Confirm `docs/TOOL_INVENTORY.md` matches actual server tools
* [x] Add a release checklist section for GitHub Actions
* [x] Add branch protection recommendation to docs

**Validation commands**

```bash
uv run python -m py_compile server.py bridge.py
uv run pytest -v
./scripts/validate.sh
./scripts/release-check.sh
```

**Definition of done**

* [x] Latest commit on `main` is green
* [x] GitHub Actions are green
* [x] Local validation passes
* [x] Release check passes
* [x] Tool count is documented once and referenced consistently
* [x] README proof section is current
* [x] CHANGELOG includes v0.3.1
* [x] GitHub release `v0.3.1` exists (shipped as v0.4.0 — merged directly)
* [x] GitHub Pages deployment is successful

---

## v0.4.0 — Tool contract and safety map v2

Goal:

Make every exposed MCP tool self-describing, safe to reason about and easy for
mq-agent to consume.

**Planned scope**

* [x] Add canonical tool contract schema
* [x] Add tool name
* [x] Add tool description
* [x] Add input schema
* [x] Add output schema
* [x] Add safety class
* [x] Add side-effect category
* [x] Add filesystem boundary notes
* [x] Add subprocess behavior notes
Deferred:

* Error model — no blocking use case.
* Per-tool examples — examples live in `docs/demo.md`.
* [x] Generate docs from tool metadata
* [x] Add CI check that docs and tool registry match

**Proposed safety classes**

```text
read-only
repo-read
repo-write
local-file-read
local-file-write
subprocess
external-app
dangerous
unknown
```

**Definition of done**

* [x] Every tool has a declared safety class
* [x] Every tool has a stable metadata entry
* [x] Tool docs are generated or verified from metadata
* [x] CI fails when a tool is undocumented
* [x] mq-agent can consume the tool metadata safely

---

## v0.5.0 — mq-agent and mqlaunch integration hardening

Goal:

Make mq-mcp a reliable backend for mq-agent and mqlaunch workflows.

**Planned scope**

* [x] Verify mq-agent can discover mq-mcp tools
* [x] Verify mq-agent can display mq-mcp tool safety classes
* [x] Verify mq-agent can dry-run mq-mcp tool calls
* [x] Verify mq-agent blocks unsafe tools without approval
* [x] Add docs for mq-agent integration
* [x] Add docs for mqlaunch integration
* [x] Add smoke test for mq-agent → mq-mcp
* [x] Add smoke test for mqlaunch → mq-agent → mq-mcp
* [x] Add example local workflow
* [x] Add troubleshooting for port conflicts and server startup

**Example target flow**

```text
mqlaunch
  ↓
mq-agent
  ↓
mq-mcp
  ↓
safe local tool execution
```

**Possible commands**

```bash
mq-agent mcp status
mq-agent mcp tools
mq-agent run-tool read_repo_file --arg path=README.md --dry-run
mqlaunch agent mcp-status
mqlaunch agent mcp-tools
```

---

## v0.6.0 — Packaged local install flow

Goal:

Make mq-mcp easy to install, update and run on a new macOS machine.

**Planned scope**

* [x] Add install script
* [x] Add uninstall script
* [x] Add upgrade script
* [x] Add shell completions if useful
* [x] Add launch command
* [x] Add optional background service mode
* [x] Add health check command
* [x] Add local config discovery
* [x] Add example `.env`
* [x] Add docs for clean reinstall

**Possible commands**

```bash
mq-mcp doctor
mq-mcp serve
mq-mcp validate
mq-mcp config path
mq-mcp tools
```

**Non-goals**

* No hidden daemon by default
* No automatic startup without explicit user choice
* No silent credentials handling

---

## v0.7.0 — Local bridge observability

Goal:

Make the MCP server and OpenAI bridge easier to inspect while running.

**Planned scope**

* [x] Add health endpoint
* [x] Add tool count endpoint
* [x] Add server info endpoint
* [x] Add request logging option
* [x] Add redacted debug mode
* [x] Add timing metrics
* [x] Add validation report output
* [x] Add JSON output for diagnostics
* [x] Add troubleshooting bundle command

**Possible commands**

```bash
mq-mcp doctor --json
mq-mcp health
mq-mcp info --json
mq-mcp report --json
mq-mcp report --validate
mq-mcp bundle --validate
```

**Safety requirements**

* Logs must not print secrets
* Debug output must redact tokens and keys
* Local paths should be shown only when useful
* Dangerous tools must remain explicit

---

## v0.8.0 — Profile templates and client setup polish

Goal:

Make mq-mcp easy to connect to different local MCP clients and mq ecosystem
tools.

**Planned scope**

* [x] Add Claude Desktop profile template
* [x] Add Codex profile template
* [x] Add OpenAI bridge profile template
* [x] Add mq-agent profile template
* [x] Add macOS local profile
* [x] Add repo-only profile
* [x] Add read-only profile
* [x] Add developer profile
* [x] Add docs for selecting the right profile
* [x] Add validation for profile files

**Example profiles**

```text
profiles/read-only.json
profiles/repo-dev.json
profiles/local-macos.json
profiles/mq-agent.json
profiles/openai-bridge.json
```

---

## v1.0.0 — Stable local MCP platform

Goal:

Make mq-mcp stable enough to be the default MCP tool layer for the mq ecosystem.

### v1.0.0 requirements

* [x] Stable server startup
* [x] Stable tool registry
* [x] Stable tool metadata schema
* [x] Stable safety classes
* [x] Stable filesystem boundary model
* [x] Stable config format
* [x] Stable validation command
* [x] Stable install flow
* [x] Complete tool docs
* [x] Complete troubleshooting docs
* [x] Complete example workflows
* [x] Green CI
* [x] Protected main branch
* [x] GitHub release
* [x] GitHub Pages documentation
* [x] No known critical safety gaps

---

## Review Engine — AI Engineering Runtime

mq-mcp is evolving beyond a local MCP tool layer into a repo-aware engineering
cognition system. The review engine adds structured, contract-driven AI review
directly into the MCP surface.

Strategic principle: better context architecture, not more AI.

---

### Phase 1 — Review Foundation (done)

Goal: make review output consistent, stable, and contract-driven.

* [x] `reviews/contracts/comment-review.md` — hard rules: severity labels,
  output format, scope, max findings, uncertainty handling
* [x] `reviews/skills/python-comment-review.md` — Python-specific guidance:
  docstrings, type hints, naming, module-level side effects
* [x] `reviews/skills/shell-review.md` — shell-specific guidance: headers,
  unquoted vars, silent errors, set -e
* [x] `reviews/skills/mcp-tool-review.md` — MCP tool guidance: Args blocks,
  safety notes, path boundary docs, naming conventions
* [x] `server.py`: `review_file`, `build_repo_context`, `list_review_contracts`
  MCP tools — review engine exposed on the MCP surface (53 tools total)
* [x] Tool docs synced: TOOL_SAFETY.md, TOOL_INDEX.md, README.md,
  tool_contracts.json — all updated to 53 tools
* [x] `reviews/golden/bridge-py-comment-review.md` — 12-finding reference
  review with reasoning notes and excluded-findings section
* [x] `reviews/contracts/architecture-review.md` — ARCHITECTURE and RISK
  severity labels; scoped to boundaries, coupling, doc vs runtime
* [x] `reviews/contracts/security-review.md` — NOTE/WARNING/RISK labels;
  scoped to subprocess injection, path traversal, prompt injection,
  secret leakage, env forwarding, osascript injection

---

### Phase 2 — Repo-Aware Intelligence (done)

Goal: give the review engine real system understanding.

* [x] `review_engine/repo_context_builder.py` — generates
  `architecture_map.json` (role of each file) and `file_summary_index.json`
  (public symbols, docstrings, line counts) from file heuristics + Python AST
* [x] `review_engine/review_router.py` — routes files to the correct skill
  by extension and path; wired into `review_file` — skill injected automatically
* [x] `review_engine/severity_engine.py` — parse_findings(), format_summary(),
  has_blocking_findings(), severity_counts(); sorts by severity then line number
* [x] `docs/architecture/SYSTEM_OVERVIEW.md` — ground-truth reference:
  runtime layers, file responsibilities, review pipeline, path safety,
  env vars, tool classes; used for drift detection
* [x] `docs/architecture/REVIEW_PIPELINE.md` — full pipeline reference:
  stages, prompt structure, severity parsing, memory persistence, MCP tools
* [x] `review_engine/callgraph_builder.py` — cross-file import graph and hub
  file detection. Outputs `review_engine/context/callgraph.json` with
  `imports`, `importers`, `hub_files`, `symbols`, and `edges`. Wired into
  `build_repo_context` (regenerated alongside architecture_map.json) and
  `review_file` / `MultiPassReviewer.review_pass` — cross-file context injected
  for every file, with hub files and their importers named explicitly.
* [x] `callgraph_builder._try_merge_repo_signal_packs()` — hook that merges
  `repo_signal_callgraph.json`, `repo_signal_symbols.json`, and
  `repo_signal_summary.json` from `review_engine/context/` when present.
  Activates automatically when repo-signal starts writing intelligence packs to
  disk; no-op until then. Status surfaced in `build_repo_context` output.
* [x] `review_engine/context_selector.py` — `ContextSelector` enforces a 12 000-
  char budget (~3 000 tokens) on injected context. Priority order: past findings
  (2) before cross-file context (3). High-priority pieces are truncated rather
  than dropped when budget is tight. Wired into `review_file` after loading
  `past_context` and `cross_file_ctx`, before either review branch.

---

### Phase 3 — Semantic Review Memory (done)

Goal: intelligent long-term memory for the review engine.

* [x] `review_engine/review_memory.py` — local persistent review history;
  `ReviewMemory` saves/retrieves findings per file, formats past context
  for injection into future reviews (max 5 findings, capped 10 entries/file)
* [x] `review_file` wired to memory: loads past context before model call,
  saves structured findings after; past findings shown as `## Previous review context`
* [x] `list_review_history` MCP tool — summary of all reviewed files
* [x] `get_last_review` MCP tool — full last review for a specific file
* [x] `reviews/skills/markdown-review.md` + `reviews/skills/json-review.md` —
  review skills for `.md` and `.json` file types; wired into review_router
* [x] Cross-file reasoning: `_build_rich_cross_file_context()` injects arch role,
  top public symbols, and last review summary (finding count + severity
  distribution) for every file that imports or is imported by the file under
  review. Backed by `callgraph.json` (Phase 2) + `ContextSelector` (Phase 2).
  Files are no longer reviewed in isolation.
* [x] Persist coding conventions extracted from reviews into architecture memory
  — deferred to v1.2.0 (Architecture memory), where it belongs structurally.

---

### Phase 4 — Multi-Pass Review Engine (done)

Goal: higher quality through structured pipeline.

* [x] `review_engine/multi_pass_reviewer.py` — `MultiPassReviewer` class:
  * Pass 1: structural analysis (responsibility, patterns, hotspots, ≤400 tokens)
  * Pass 2: contract-driven review enriched with structure context (≤2048 tokens)
  * Pass 3: consistency pass — doc vs runtime divergence (docstrings, names,
    type hints vs actual behavior; ≤1024 tokens)
  * Pass 4: deduplication — merges Pass 2 + Pass 3 findings, keeps highest
    severity per location, drops near-duplicate bodies (pure Python, no API call)
* [x] `review_file(deep=True)` — single-pass stays default; `deep=True` runs
  all 4 passes, returns formatted + deduplicated findings, ~3x API calls

---

### Phase 5 — Advanced Engineering Review (done)

* [x] `--risk` mode: `mode="security"` in `review_file` via `reviews/contracts/security-review.md`
  covers subprocess injection, path traversal, prompt injection, secret leakage,
  env forwarding, osascript injection
* [x] `review_engine/drift_detector.py` — `DriftDetector` checks: tool count vs
  README/TOOL_SAFETY.md/tool_contracts.json, contract coverage (all tools in JSON),
  phantom contracts (JSON tools not in server), safety doc coverage, arch map freshness
* [x] `detect_architecture_drift` MCP tool — exposes DriftDetector on the MCP surface

---

### Phase 6 — Autonomous Review Runtime (done)

* [x] `review_diff` MCP tool — continuous review triggered by git diff: reviews all
  `.py/.sh/.md/.json` files changed in the working tree or staging area, capped at 10
* [x] `review_repo` MCP tool — agentic review: prioritizes the least-recently-reviewed
  Python files in the repo (uses review memory to order by staleness), max 20 files
Deferred:

* Review TUI: severity history, semantic context display — out of scope for CLI.

---

## Runtime Consolidation

mq-mcp has reached a transition point. The system no longer lacks capability.

The functional capacity already exceeds many established AI runtime projects.
What was missing was a central model for how the system understands itself.

`docs/RUNTIME_CONTRACT.md` is the first output of this phase — the authoritative
identity contract. The remaining interventions make the runtime self-inspecting,
self-documenting, and structurally resistant to architectural drift.

Strategic principle: **no new features until the existing runtime is
self-describing, verifiable, and self-reflective**.

---

### v1.1.0 — Runtime self-inspection

Goal: the runtime can analyze its own architecture, verify its own contracts,
and surface drift between documentation and implementation.

* [x] `review_runtime_contract` MCP tool — reviews `docs/RUNTIME_CONTRACT.md`
  against actual server state: structural checks (path resolvers, no-auto-commit,
  _redacted_env) + AI architecture pass with injected tool count and safety class
  breakdown
* [x] Extend `detect_architecture_drift` — checks 8-10: RUNTIME_CONTRACT.md
  existence (RISK), freshness relative to server.py (NOTE/WARNING), and reference
  document existence for all docs listed in the contract's reference table
* [x] `list_architecture_docs` MCP tool — inventory of all docs in
  `docs/architecture/`, with last-modified timestamps and freshness status
  relative to `server.py` mtime
* [x] `review_architecture_doc` MCP tool — applies the `architecture` review
  contract to a named architecture document, injecting current runtime state
  (tool count, safety classes, actual server mtime) so the model can detect
  stale counts, incorrect classifications, and undocumented behaviors
* [x] Cross-file semantic similarity: `_build_rich_cross_file_context()` pulls
  architecture role, top public symbols, and last review summary for every file
  that imports or is imported by the file under review. Injected into both
  single-pass and deep-mode `review_file`. Removes the file-isolation barrier.
* [x] Golden reviews for `.md` and `.json` file types —
  `reviews/golden/system-overview-md-markdown-review.md` (5 findings:
  stale tool count, incomplete router table, stale pipeline diagram, missing
  file responsibilities, static date pattern) and
  `reviews/golden/tool-contracts-json-review.md` (5 findings: version drift,
  Swedish descriptions, free-text resolver field, empty examples, undeclared
  side_effects vocabulary).

---

### v1.2.0 — Architecture memory

Goal: durable, structured memory for design decisions and architectural intent —
not just review findings.

The current `review_engine/memory/review_history.json` stores what the review
engine found. Architecture memory stores why the system is designed as it is.

* [x] `architecture_memory/` directory — structured ADR-style entries:
  `decisions/` (ADR-001–005), `rejected/` (REJ-001), `boundaries/` (BND-001–002),
  `philosophy/` (PHI-001–002). 8 seed entries covering path resolvers, no-auto-commit,
  safety classes, review contracts, secret handling, cognition ownership,
  execution vs orchestration, determinism, and context quality.
* [x] `review_engine/architecture_memory.py` — `ArchitectureMemory` class: `list_all()`,
  `list_by_category()`, `get(id)`, `relevant_for(file_path)`, `format_context_block()`,
  `record()`. Relevance matching by area keyword against file path; philosophy entries
  match all files.
* [x] `list_architecture_decisions` MCP tool — lists all entries with ID, status,
  category, title (Class A, read-only)
* [x] `get_architecture_decision` MCP tool — returns full text by ID (Class A)
* [x] `record_architecture_decision` MCP tool — writes a new ADR to
  `architecture_memory/{category}/` (Class C, does not commit)
* [x] ADR injection in `review_file` — `format_context_block()` injects up to 3
  relevant ADRs (decision body, capped at 300 chars each) at priority 1 in
  `ContextSelector` — highest priority, before past findings and cross-file context.
  Deep mode prepends ADRs to `cross_file_ctx`.
* [x] `review_engine/convention_extractor.py` — `ConventionExtractor` runs a single
  model call to extract generalizable coding conventions from review findings.
  Output format: `CONVENTION / AREA / RATIONALE` blocks, parsed into structured entries.
  Deduplicates against existing convention titles before writing.
* [x] `extract_coding_conventions` MCP tool — loads last review from ReviewMemory,
  runs ConventionExtractor, saves each convention to `architecture_memory/decisions/`
  with `status: convention`. Conventions are immediately injected into future reviews
  of matching files via the existing ADR context mechanism (Class C).

---

### v1.3.0 — Orchestration boundary formalization

Goal: make the mq-agent / mq-mcp boundary explicit, machine-readable, and
verifiable — not just documented in prose.

* [x] `docs/ORCHESTRATION_CONTRACT.md` — formal contract defining:
  * what mq-agent is allowed to invoke
  * what return shapes it can rely on
  * what side effects it must never assume
  * how context flows from mq-agent into mq-mcp and back
* [x] Document cross-repo input/output contracts:
  * repo-signal exports repo intelligence packs
  * mq-image-analyze exports visual analysis JSON
  * mq-hal exports runtime and model health summaries
  * mq-agent routes review/orchestration requests to mq-mcp
* [x] `validate_orchestration_contract` MCP tool — verifies that the current
  tool set satisfies the orchestration contract: all caller-visible tools are
  documented, no undeclared side effects, no missing error prefixes
* [x] Profile validation: verify that each profile in `profiles/` restricts
  tool access to the minimum required for its declared use case
* [x] Semantic coupling audit: error prefix consistency checked; profile
  max-class violations found and corrected across 5 profiles

---

### v1.4.0 — Semantic memory layer

Goal: give the runtime a proper long-term knowledge store that is separate
from architecture decisions (ADRs) and review history. Blueprint §8.

The distinction matters:

```text
architecture_memory/  — decisions, boundaries, philosophy (structural)
review_engine/memory/ — per-file review history (operational)
semantic_memory/      — long-term reusable knowledge (semantic)
```

**What semantic memory stores:**

* Summaries of README, ROADMAP, and key architecture docs
* Contracts and review examples (indexed, not raw text)
* Extracted conventions (already done via extract_coding_conventions)
* Tool docs and safety notes
* Cross-repo facts (e.g. "repo-signal outputs callgraph.json to disk")

**What it does NOT store:**

* Entire raw repos
* Generated build artifacts
* Large binaries or noisy logs

Items:

* [x] `semantic_memory/` directory + `SemanticMemory` class with
  `store(key, content, tags)`, `search(query, max=5)`, `get(key)`, `list()`
* [x] `store_semantic_memory` MCP tool — writes a named knowledge item with
  tags for retrieval (Class C, writes to `semantic_memory/`)
* [x] `search_semantic_memory` MCP tool — keyword/tag search over stored items,
  returns ranked matches (Class A)
* [x] `get_semantic_memory` MCP tool — retrieves a specific item by key (Class A)
* [x] Bootstrap ingestion: index README, ROADMAP, RUNTIME_CONTRACT.md,
  ORCHESTRATION_CONTRACT.md, TOOL_SAFETY.md into semantic_memory at startup
  (lazy, on first search)
* [x] Integration with `review_file` context: semantic memory injected at
  priority 0 (above ADRs) when a match is found for the file being reviewed
* [x] `list_semantic_memory` MCP tool — inventory of stored items (Class A)
* [x] Docs: update ORCHESTRATION_CONTRACT.md §3 declared side effects table

---

### v1.5.0 — Risk analysis layer

Goal: go beyond doc review — give the runtime explicit risk and security
reasoning modes. Blueprint §10.

The review engine already has severity levels (RISK, ARCHITECTURE, WARNING).
This phase adds structured risk *modes* so callers can request targeted
security or architecture analysis without running a full review.

**Risk modes:**

```text
security  — subprocess safety, shell injection, env leakage, unsafe fs access
            secret exposure, path traversal, MCP exposure surface
risk      — class D tools invoked without approval gates, missing contracts,
            undeclared side effects, stale safety docs
architecture — boundary violations, coupling, responsibility drift,
               cross-repo contract gaps
```

Items:

* [x] `risk_review_file` MCP tool — targeted risk pass on a single file with
  declared mode (`security`, `risk`, `architecture`). Returns findings using
  the fixed severity vocabulary (CRITICAL/RISK/WARNING). Class A.
* [x] `risk_review_diff` MCP tool — risk pass over current git diff. Same
  modes. Class A.
* [x] Risk contract in `reviews/contracts/risk-review.md` — defines what the
  security/risk/architecture passes look for and how to format findings
* [x] Security skill in `reviews/skills/security-review.md` — file-type-aware
  security patterns (Python subprocess, shell, env, path)
* [x] Severity engine update: add `CRITICAL` level above `RISK` for findings
  that represent immediate exploitable vulnerabilities
* [x] `detect_security_patterns` helper — grep-based pre-scan for known
  dangerous patterns (`os.system`, `eval`, `exec`, `shell=True`, hardcoded
  secrets) before API call; injects findings as context
* [x] Integration: `review_file(mode="risk")` routes through the risk contract
  rather than the standard comment contract

---

### v1.6.0 — Generated artifacts + repo-signal merge

Goal: close the loop between repo-signal's intelligence output and mq-mcp's
context builder. Blueprint §6.1, §3.3.

repo-signal already has a merge hook in `callgraph_builder._try_merge_repo_signal_packs()`.
This phase activates it fully by defining the on-disk format and adding the
generated artifacts directory structure.

**Expected repo-signal output files (when repo-signal writes them):**

```text
review_engine/context/repo_signal_callgraph.json  — merged into callgraph.json
review_engine/context/repo_signal_symbols.json    — merged into symbol index
review_engine/context/repo_signal_summary.json    — repo-level health summary
```

**Generated artifacts directory:**

```text
generated/
├── symbols/          — symbol_index.json, per-file symbol exports
├── callgraphs/       — callgraph snapshots with timestamps
└── architecture/     — architecture_map.json, ownership_map.json
```

Items:

* [x] `generated/` directory with `.gitkeep` and `generated/.gitignore`
  (exclude snapshots from version control)
* [x] `build_repo_context` extended: write `architecture_map.json` to
  `generated/architecture/` in addition to `callgraph.json`
* [x] `architecture_map.json` schema: maps file path → role label, public
  symbols, last review timestamp, hub score
* [x] `ownership_map.json` schema: maps file path → author (from git blame),
  change frequency, last modified
* [x] `export_symbol_index` MCP tool — writes current callgraph symbols to
  `generated/symbols/symbol_index.json` in a format repo-signal can consume
  (Class C)
* [x] Activate `_try_merge_repo_signal_packs()`: once repo-signal publishes
  its packs, the merge hook auto-activates; document the expected file paths
  and schema in `docs/ORCHESTRATION_CONTRACT.md §5`
* [x] `repo_signal_status` MCP tool — reports whether repo-signal packs are
  present, their age, and whether they have been merged into the callgraph
  (Class A)

---

### v1.10.0 — Learning Contract Layer

Goal: add a deterministic learning layer that captures verified engineering
lessons from Codex, Claude, mq-agent, mq-hal and manual operator sessions.
Learning should improve review context, semantic memory, runbooks and agent
guidance without weakening mq-mcp safety boundaries.

This is a controlled memory/runtime layer, not a self-learning agent. It should
capture:

```text
What worked?
Why did it work?
How was it verified?
When should the same pattern be used again?
```

**Planned structure**

```text
learn_engine/
├── __init__.py
├── models.py
├── store.py
├── redaction.py
├── summarize.py
├── promote.py
└── validators.py

schemas/
└── learning.schema.json

docs/
├── LEARNING_CONTRACT.md
└── LEARNING_MODEL.md
```

**MCP tools**

Class A — read-only:

* [x] `list_learnings`
* [x] `search_learnings`
* [x] `get_learning`
* [x] `summarize_learnings`
* [x] `learning_status`
* [x] mq-agent compatibility aliases: `learn_status`,
  `search_learned_patterns`, `explain_learned_pattern`
* [x] `learn_hygiene` report for duplicates, invalid records,
  low-confidence storage, missing validation, and hygiene status

Class C — controlled write:

* [x] `record_learning`
* [x] `learn_from_review`
* [x] `learn_from_diff`
* [x] `promote_learning`
* [x] `bootstrap_learning_memory`

Class C tools may write only within the learning, semantic memory, runbook,
architecture memory, `AGENTS.md`, or `CLAUDE.md` promotion scope. They must not
commit, push, mutate router policy, mutate safety classes, or approve tool calls.

**Storage model**

```text
learn_engine/memory/learning_events.jsonl  — raw learning events
learn_engine/memory/lessons.json           — normalized lessons
semantic_memory/store.json                 — searchable promoted lessons
```

Learning must reuse the existing semantic memory layer for searchable knowledge
instead of creating a competing memory system.

**Safety contract**

Learning may influence future review context, runbooks, summaries, and
recommendations.

Learning must not:

* execute commands
* mutate router policy
* mutate safety classes
* mutate allowlists
* approve tool calls
* write `AGENTS.md` or `CLAUDE.md` without explicit confirmation
* store secrets
* store chain-of-thought

**Promotion model**

Promotion previews use the read-only MCP tool `promote_learning`:

```text
promote_learning(learning_id=<id>, target="runbook")
promote_learning(learning_id=<id>, target="agents-md")
promote_learning(learning_id=<id>, target="claude-md")
promote_learning(learning_id=<id>, target="architecture-memory")
```

The tool writes nothing; applying a preview remains an explicit, separate
operation.

Allowed promotion targets:

* `docs/RUNBOOK.md`
* `AGENTS.md`
* `CLAUDE.md`
* `architecture_memory/`
* `semantic_memory/store.json`

**Non-goals**

* No self-training
* No chain-of-thought storage
* No hidden uploads
* No autonomous tool loops
* No safety policy mutation
* No router or allowlist changes based on learned content

**Definition of done**

* [x] `docs/LEARNING_CONTRACT.md` and `docs/LEARNING_MODEL.md` exist.
* [x] `schemas/learning.schema.json` validates all stored lessons.
* [x] Learn tools are listed in README, TOOL_INDEX, `docs/TOOL_SAFETY.md`, and
  `docs/tool_contracts.json`.
* [x] Read tools are classified as Class A.
* [x] Write and promotion tools are classified as Class C.
* [x] Secret redaction runs before any learning is written.
* [x] Promotion defaults to dry-run.
* [x] Tests prove learn tools cannot execute commands, mutate allowlists,
  commit, push, or write outside allowed paths.
* [x] Compatibility alias tests lock `mq-agent learn status/search/explain`
  tool names.
* [x] Release Gate v2 includes `learn_contract_valid`,
  `learn_alias_tools_present`, and `learn_hygiene_pass` so the learn contract,
  mq-agent aliases, and memory hygiene are visible before release.
* [x] `scripts/validate.sh` passes.
* [x] `scripts/release-check.sh` passes.

---

## Long-term ideas

These are intentionally not scheduled yet.

**Model routing strategy** — three tiers matched to task depth:

| Mode | Model | Use case |
| --- | --- | --- |
| Fast | Local small (qwen3:4b, llama3) | Single-file comment review, quick checks |
| Deep | Local large (qwen3:14b, deepseek-coder) | Multi-pass review, architecture analysis |
| Architecture | Cloud (GPT-4, Claude Opus) | Cross-repo reasoning, design decisions |

The fast tier enables offline-first review with no API cost. The routing
decision should be made automatically based on file size, review mode, and
available local models.

**Review TUI** — terminal-native review surface showing severity history,
cross-file graph, semantic context panel, and architecture role for the
current file. Leverages `callgraph.json` and `architecture_map.json` as
data sources.

Other ideas:

* Bridget voice mode
* Bridget terminal avatar mode
* local event history
* repo health history
* MCP tool marketplace
* integration with mq-ums
* cross-repo tool inventory
* visual safety map — runtime dependency graph, orchestration topology
* generated architecture diagrams from architecture_memory
* drift visualization: doc vs implementation divergence over time
* demo videos or GIFs

---

## Design principles

mq-mcp should remain:

* local-first
* explicit
* safe by default
* repo-aware
* path-bounded
* testable
* observable
* easy to validate
* easy to disable
* useful without hidden automation

The server should expose tools.

It should not become an unrestricted remote-control layer.

---

## Safety principles

mq-mcp must never:

* expose arbitrary filesystem access by default
* run subprocess tools silently
* ignore path boundaries
* leak API keys
* print secrets in logs
* mutate repositories without explicit tool intent
* hide dangerous behavior behind friendly names
* treat AI-generated requests as automatically trusted

Every powerful tool must have:

* a safety class
* documented inputs
* documented outputs
* tests
* error handling
* explicit approval behavior when used by higher-level agents

---

## Current recommended next step

No scope is committed. Repo-context evidence hardening (ADR-008), the Bridget
interactive session foundation, CG-2.1/CG-2.2, the learn extractor and Bridget
v2 Phases 0-6 have shipped. Do not rebuild them under their old version labels.

Bridget Phase 7 is done: usage does not justify more memory or surface (see
"Phase 7 — Long-term validation" below). Retiring any Bridget flag needs its own
decision; none is deprecated.

Keep validating releases with `./scripts/release-check.sh` and only add new
tool surface when safety metadata, tests, profiles, and docs move with it.

### Stack cockpit tool

Status: done, shipped in v2.3.0 (#135).

Gap: mq-agent owns `mq-agent stack cockpit --json`
(`mq_stack_cockpit.schema.json`) and mq-hal already reads it for
`mq-hal stack`, but mq-mcp had no stack-wide view. Agents had to fan out
per-repo calls and only reached the repos in `MQ_MCP_LOCAL_REPOS`, which
misses macos-scripts and mqobsidian.

Scope:

* [x] `mq_stack_cockpit` — Class A, no parameters, one fixed subprocess
  through `stack_bridge.py`; JSON returned unchanged, failures redacted
* [x] safety class, tool contracts, tool surface, profiles, docs, tests

Later candidates, only if the cockpit proves useful: `mq-agent stack
provenance` and `stack compatibility`, which also have owned schemas.

---

## Runtime Truth + Safety Governance (done — historical)

Goal: evolve `mq-mcp` from a local MCP lab into a stable, verifiable, and safe local control plane for the MQ ecosystem.

The goal is not more tools first. The goal is better feedback between:

```text
runtime → tools → safety metadata → docs → validation → release
```

When that chain is stable, the system can carry more integrations without creating drift between code, documentation, and actual behavior.

**Why this matters now**

The repo has grown quickly and now contains 76 MCP tools, a review engine, semantic memory, safety classes, an OpenAI bridge, profiles for multiple clients, and integration with mq-hal and repo-signal. The following signals can start to drift apart independently:

* README status and version badge
* VERSION, CHANGELOG, GitHub release
* docs/stability.json
* runtime tool count
* docs/TOOL_SAFETY.md, TOOL_INDEX.md, actual MCP tool discovery

This is a system problem, not a series of isolated documentation errors.

**Guiding principles**

```text
1.  Runtime is the truth.
2.  Documentation must be verified against runtime.
3.  Safety metadata must be machine-readable.
4.  New tools may not be added without a contract.
5.  Release may not happen if VERSION, README, CHANGELOG, and docs are out of sync.
6.  Semantic memory should be curated, not just accumulated.
7.  The review engine should audit system contracts, not just code style.
8.  Class C/D tools must always have explicit boundaries.
9.  Generated docs must be separated from handwritten analysis.
10. mq-mcp should be local-first, explicit, and verifiable.
```

---

## Phase 1 — Stop version and documentation drift

Goal: get all public signals to say the same thing.

**Tasks**

* [x] Verify that `VERSION` matches the intended current release.
* [x] Update the README version badge.
* [x] Update the README status line.
* [x] Verify that `CHANGELOG.md` has an entry for the current version.
* [x] Verify that `docs/stability.json` matches the current version.
* [x] Verify that the GitHub release/tag matches the current version.
* [x] Fix any CI failure before the next release.
* [x] Remove or ignore cache directories that should not be version-controlled, e.g. `.mypy_cache`.

**Definition of done**

* [x] `git status` is clean after changes.
* [x] `./scripts/validate.sh` passes.
* [x] README, VERSION, CHANGELOG, and release status are in sync.
* [x] The repo shows a consistent version externally and internally.

---

## Phase 2 — Runtime Truth Gate

Goal: build a check that blocks release when the repo describes itself incorrectly.

**New files**

```text
scripts/check-runtime-truth.sh
tests/test_runtime_truth.py
```

**Checks**

* [x] `VERSION` exists and is semver-compatible.
* [x] README and README badge contain the same version as `VERSION`.
* [x] `CHANGELOG.md` and `docs/stability.json` contain the same version.
* [x] README tool count matches actual runtime discovery.
* [x] All runtime tools are present in `docs/TOOL_SAFETY.md`.
* [x] All tools in `docs/TOOL_SAFETY.md` exist in runtime.
* [x] All Class C/D tools have explicit safety metadata.

The script must emit clear error messages, for example:

```text
MQ_MCP_RUNTIME_TRUTH_ERROR: VERSION mismatch between VERSION and README
MQ_MCP_RUNTIME_TRUTH_ERROR: tool count mismatch between README and runtime
MQ_MCP_RUNTIME_TRUTH_ERROR: tool missing from docs/TOOL_SAFETY.md
```

**Definition of done**

* [x] `scripts/check-runtime-truth.sh` is called by `scripts/validate.sh`.
* [x] CI fails if version, tool count, or safety docs drift apart.
* [x] Error messages are clear enough to locate and fix drift quickly.

---

## Phase 3 — Tool Registry

Goal: make tool metadata a first-class part of the runtime.

**New file:** `mq-mcp/tool_registry.py`

Each tool must declare:

```python
{
    "name": "read_repo_file",
    "category": "repo",
    "safety_class": "A",
    "read_only": True,
    "writes_files": False,
    "uses_subprocess": False,
    "uses_network": False,
    "requires_api_key": False,
    "resolver": "resolve_repo_file",
    "description": "Reads a file inside the repository root",
}
```

**New outputs**

```text
generated/tool-index.json
generated/tool-safety.json
generated/runtime-contract.json
```

**New commands**

```bash
mq-mcp tools --json
mq-mcp tools --safety
mq-mcp tools --markdown
```

**Definition of done**

* [x] Tool metadata can be exported as JSON.
* [x] Tool safety can be exported in machine-readable form.
* [x] `TOOL_INDEX.md` can be generated or validated from runtime.
* [x] README no longer needs to be the sole source of tool count.

---

## Phase 4 — Safety Contract Enforcement

Goal: make the safety model stricter and testable.

**New files**

```text
scripts/check-tool-contracts.sh
tests/test_tool_contracts.py
tests/test_safety_classes.py
```

**Class A — repo-scoped read-only**

* [x] may only read repo-scoped files/data
* [x] may not write, run subprocess, or open apps
* [x] does not require an API key

**Class B — external/system read-only**

* [x] may read system status or external read-only data
* [x] may not write files or change system state
* [x] external access must be documented

**Class C — controlled write**

* [x] may write only within a clearly defined scope
* [x] may not commit automatically
* [x] must return the modified path and document rollback or limitation
* [x] must have a test for path safety

**Class D — subprocess/open-app/system effect**

* [x] must be explicit and document the system effect
* [x] must have a clear command boundary
* [x] should be avoided in automated workflows
* [x] must be identifiable in tool metadata

**Definition of done**

* [x] A new tool without complete metadata causes validation to fail.
* [x] Class C/D tools are easy to locate.
* [x] `docs/TOOL_SAFETY.md` can be checked against runtime.

---

## Phase 5 — Review Engine Contracts

Goal: make the review engine a system auditor, not just a code reviewer.

**New contract files**

```text
review_engine/contracts/runtime_truth.md
review_engine/contracts/safety_contract.md
review_engine/contracts/release_readiness.md
review_engine/contracts/memory_hygiene.md
review_engine/contracts/orchestration_boundary.md
```

**New review modes:** `review_runtime_truth`, `review_safety_contract`, `review_release_readiness`, `review_memory_hygiene`, `review_orchestration_boundary`

**The review engine must detect**

* [x] version drift, tool count drift, missing safety class
* [x] docs/runtime mismatch, stale architecture docs, stale semantic memory
* [x] unclear Class C/D boundaries, release blockers
* [x] skill/docs mismatch, orchestration boundary violations

**Definition of done**

* [x] `review_repo` can flag system drift.
* [x] `review_diff` can detect when a new tool is missing safety metadata.
* [x] Review results can be fed into semantic memory without creating noise.

---

## Phase 6 — Semantic Memory Hygiene

Goal: semantic memory should be curated knowledge, not just accumulated text.

**New files**

```text
semantic_memory/POLICY.md
semantic_memory/schema.json
scripts/check-semantic-memory.sh
tests/test_semantic_memory_policy.py
```

**Memory item schema**

```json
{
  "key": "mq-mcp.tool-safety-model",
  "type": "fact | decision | convention | summary | warning",
  "source": "README.md",
  "version": "1.9.0",
  "tags": ["safety", "tools"],
  "created_at": "2026-05-29",
  "updated_at": "2026-05-29",
  "confidence": "high",
  "content": "..."
}
```

**Policy must define:** what may/may not be stored, how old entries are marked, how conflicts and replacements are handled, how sources are cited, how facts are distinguished from interpretation, how bootstrap may be used, and how stale memory is detected.

**New command:** `mq-mcp memory audit` — shows stale, duplicate, conflicting, and sourceless items.

**Definition of done**

* [x] Semantic memory can be audited.
* [x] Bootstrap does not overwrite valuable ADRs without a policy rule.
* [x] The review engine can use memory without mixing old and new truth.

---

## Phase 7 — Orchestration Boundary

Goal: clarify exactly what `mq-mcp` does compared to other MQ repos.

**Role division**

| Repo               | Role                                                          |
| ------------------ | ------------------------------------------------------------- |
| `mq-mcp`           | local tool surface, safety, bridge, memory, review            |
| `mq-agent`         | planner, orchestrator, routing, and agent flows               |
| `mq-hal`           | system status, reports, and environment analysis              |
| `repo-signal`      | repo health, publish readiness, and scoring                   |
| `mq-image-analyze` | visual perception, screenshots, diagrams, and image reasoning |

**Files to update:** `docs/orchestration-boundary.md`, `docs/integration.md`, `README.md`, `profiles/`

README must answer: when is each repo used, which tools may run automatically, which require an explicit human decision, and where the boundary between orchestration and execution lies.

**Definition of done**

* [x] A new user understands what `mq-mcp` is.
* [x] An agent can decide when to use `mq-mcp`.
* [x] Class C/D tools are clearly separated from read-only flows.

---

## Phase 8 — Release Gate v2

Goal: make release a system test, not just a version bump.

**Files to update:** `release.sh`, `scripts/release-check.sh`, `scripts/validate.sh`

The release gate must run `check-runtime-truth.sh`, `check-tool-contracts.sh`, `check-semantic-memory.sh`, and `validate.sh`. Release must be blocked if any of the following are true: version drift, wrong README badge, CHANGELOG missing the version, stale `docs/stability.json`, wrong tool count, safety docs missing a tool, runtime missing a documented tool, absent Class C/D metadata, corrupt semantic memory, out-of-sync generated artifacts, or red CI.

**Definition of done**

* [x] The release process catches system drift before tagging.
* [x] Release output clearly shows what was verified.
* [x] Release can be run with `--dry-run`.

---

## Phase 9 — Generated Docs Discipline

Goal: reduce manual documentation drift by separating what is generated from what is handwritten.

```text
generated docs = what the system actually exposes
handwritten docs = why the system is designed that way
```

**Generated:** `generated/tool-index.json`, `generated/tool-safety.json`, `generated/runtime-contract.json`, `generated/release-state.json`, `generated/profile-index.json`

**Handwritten:** `README.md`, `ROADMAP.md`, `SAFETY_MODEL.md`, `docs/security.md`, `docs/integration.md`, `docs/orchestration-boundary.md`

**Definition of done**

* [x] Generated artifacts can be reproduced deterministically.
* [x] Validation fails if generated artifacts are out of sync.
* [x] README uses summaries rather than duplicating tool truth.

---

## Bridget — Context-Aware Execution Assistant (Roadmap v2)

**The core architecture boundary** — the most important rule in this document:

```text
Bridget stores context.
mqobsidian stores knowledge.
mq-agent orchestrates work.
CodeGraph provides context.
```

**Strategic principle:** better context quality, not more features.

**Non-goals:** no autonomous loops; no cloud memory; no new Class D tools; no orchestration logic inside Bridget; session history is not long-term memory; graph data is not observation evidence.

```text
CodeGraph (context) ─► Bridget (execute) ─► mq-agent (plan)
mqobsidian (knowledge) ─► Bridget (learn candidates)
Bridget ─► mq-mcp (tools)
```

### Memory boundary

Protects against Bridget slowly becoming a parallel memory system:

```text
Conversation history is context, not evidence.
Session logs never promote themselves.
Bridget may suggest learning but never write learning autonomously.
```

### CodeGraph boundary

A key lesson from Phase 12, documented where people will actually find it:

```text
Graph data ≠ observation evidence.
```

Status legend: `(done)` shipped · `(partial)` fragment exists · `(planned)` not started.

### Phase 0 — Boundaries and principles (done)

Make the architectural boundaries explicit as an ADR: Bridget stores context; mqobsidian stores knowledge; mq-agent plans; CodeGraph provides context. Conversation history is context, not evidence; session logs never promote themselves; Bridget may *suggest* learning but never writes learning autonomously; graph data is not observation evidence.

* [x] ADR documenting the four boundaries
* [x] Principles recorded in this roadmap and the orchestration-boundary docs

### Phase 1 — Close the learn loop (done)

Make learning a natural part of conversations. The `learn_*` tools already exist server-side (`learn_from_review`, `learn_from_diff`, `learn_extract_from_last_review`); this wires them into the Bridget CLI with an approval gate.

* [x] Suggest reusable learn candidates at end of session (no write without approval)
* [x] `bridget --learn-last` runs learn_from_review/diff, shows preview, auto-redacts
* [x] Learning provenance (`learning_origin: user | bridget | review | diff`)
* [x] Context-aware lesson injection (filter by repo / risk / file / task; bound prompt growth)

### Phase 2 — Working memory (done)

Remember recent conversations without becoming a knowledge system. `bridget_context.py` already keeps a rolling session window (currently `~/.mq/bridget-context.md`).

* [x] Rolling session memory with bounded window
* [x] Per-day session logs (`bridget_memory/sessions/YYYY-MM-DD.jsonl`)
* [x] `bridget --history` (date / summary / tools used)
* [x] `bridget --forget <date>` (delete one day)
* [x] Bounded injection (≤3 sessions, ≤500 chars each, ≤7 days)
* [x] Never persist API keys / secrets / credentials

### Phase 2.5 — Memory boundary (done)

* [x] Document that sessions are temporary, never auto-promote, never count as evidence, may only *suggest* learning
* [x] No hidden persistence

### Phase 3 — Context awareness (done)

Bridget starts informed.

* [x] Auto repo detection (git_status, list_repo_files → inject repo / branch / dirty files)
* [x] Recent-work injection (get_last_review, git_diff)
* [x] `bridget --project <repo>` persistent session context
* [x] `bridget --continue` (last project / branch / changed files / recent review)

### Phase 3.5 — CodeGraph awareness (done)

Use CodeGraph as context only — never a producer (no CodeGraph → memory-observation.v1). `--search` / `--search-global` already provide semantic repo search.

* [x] Semantic repo search (`--search`, `--search-global`)
* [x] Symbol lookup
* [x] Dependency lookup
* [x] Hotspots / call-graph search
* [x] Graph snapshot and diff queries (`--snapshot`, `--graph-diff`)

### Phase 4 — Delegation to mq-agent (done)

Bridget executes; mq-agent plans. Shipped as `--workflow` (thin entrypoint delegating to `mq-agent workflow`; holds no state, selects no tools).

* [x] `bridget --workflow "<goal>"` delegates to mq-agent (`bridget_workflow.py`)
* [x] Auto-suggest delegation for multi-step / cross-repo / complex tasks
* [x] `docs/bridget-agent-boundary.md` (Bridget = 1–5 steps, local execution; mq-agent = planning, cross-repo, long-running)

### Phase 5 — Terminal presence (done)

* [x] Voice mode (`--voice-on`, `bridget_voice.py`); spinner during thinking
* [x] Status indicators (thinking / responding / approval)
* [x] `bridget --quiet` (no visual effects)

### Phase 6 — Real usage metrics (done)

* [x] Capture commands / sessions / delegations / learning-suggestions per day
* [x] Accepted-learning, history-hit, context-hit counts
* [x] Simple dashboard (helped / delegated / suggested / accepted)

### Phase 7 — Long-term validation (done)

* [x] Gather evidence: are sessions / lessons / CodeGraph / delegation useful? is more memory needed?
* [x] Make the evidence trustworthy first (#138, #139)

Evidence first had to be repaired. Before #138, 51 of 126 logged sessions were
the `validate.sh` README smoke writing into `~/.mq/bridget-history.jsonl`, the
same history that is injected into Bridget's prompt. Delegations counted
summaries mentioning "mq-agent" (43, real 0), and history/context hits did not
measure use. Now:

* `MQ_BRIDGET_CONTEXT_DIR` isolates every smoke run; the 51 smoke entries were
  removed from the operator history (backup kept locally), leaving 75 real
  sessions.
* The dashboard counts delegations from `--workflow` runs and learning from
  `record_learning` / `brain_record_learning` calls. A real isolated
  `--workflow` run recorded exactly one delegation.
* `scripts/check-bridget-smoke.sh` reports a missing key as SKIP (exit 2), and
  `validate.sh` names skipped groups in its final line.

Findings (operator history 2026-06-28..2026-11-01, shell history from
2026-08-19; in-chat use is limited to `/help`, `/status`, `/clear`):

```text
Used:      --chat (67 sessions, ~4/week); repo reading/search, git status,
           repo-signal; macOS app control and skills since October
Not used:  delegation (0 --workflow runs), learning via Bridget (2 calls,
           0 lessons with Bridget as source), the flags below
Decision:  no more memory or surface; Bridget stays a repo reader and
           operator console
```

Flag map. All are kept; deprecating any of them is a separate decision.

| Flag | Operator use | Depends on it | Overlaps with |
| --- | --- | --- | --- |
| `--project` | 0 | pin read by `--continue`, CodeGraph lookups, co-change, snapshot, session recording; 5 test files | cwd git detection |
| `--continue` | 0 | 1 test file, docs | automatic injection of the last 3 sessions (7 days) |
| `--history` | 0 | 2 test files, docs | `--dashboard` (counts only) |
| `--forget` | 0 | 1 test file, docs | none: the only way to delete a day of history — keep |
| `--symbol`, `--dependencies`, `--hotspots` | 0 | `tests/test_codegraph_lookup.py`, docs | `codegraph explore` CLI and MCP |
| `--co-change` | 0 | mq-agent `cochange_observation.run_cochange` (`--json`), 2 test files | none — CG-2 evidence source; keep |
| `--snapshot`, `--graph-diff` | 0 | 1 test file each, CG-2.2 snapshots | none (CG-2.2 artifact) |

Resolved observation, outside this repo: the verification `--workflow` run
failed at the `mqlaunch selftest` step inside mq-agent, while `mqlaunch
selftest` passed when run directly. There were two causes:

* The tool gave selftest 15 s and reported the timeout as a failure
  (MCamner/mq-agent#438, fixed in #142 and MCamner/mq-agent#439).
* Under the launchd service, the exported `OPENAI_API_KEY` broke the rotation
  smoke test, and the run record cut off the failing line
  (MCamner/mq-agent#440).

Both issues are closed.

* Explicitly deferred: autonomous loops, cloud memory, generic memory engine, CodeGraph producer, promotion logic, score merge, observation integration.

### Recommended build order

This is the active Bridget backlog. It is intentionally smaller than the full
roadmap: older release sections above are historical, and explicitly deferred
items do not count as current work.

```text
1. Phase 0    Boundaries
2. Phase 3    Context awareness
3. Phase 1    Learn loop
4. Phase 4    mq-agent delegation (finish auto-suggest + boundary doc)
5. Phase 2    Working memory
6. Phase 2.5  Memory boundary
7. Phase 3.5  CodeGraph awareness
8. Phase 5    Terminal presence
9. Phase 6    Metrics
10. Phase 7   Validation
```

> Bridget is a context-aware execution assistant with local working memory, intelligent delegation, and CodeGraph-assisted understanding — long-term knowledge stays in mqobsidian, orchestration stays in mq-agent.

---

**Priorities (historical — from the Runtime Truth phase, all done)**

Do first: fix CI failure → sync VERSION/README/CHANGELOG/GitHub release → add `scripts/check-runtime-truth.sh` → wire it into `scripts/validate.sh` → verify tool count and `docs/TOOL_SAFETY.md` against runtime.

Do next: introduce `tool_registry.py` → generate tool-index from registry → add `check-tool-contracts.sh` → add `semantic_memory/POLICY.md` → add review contracts for runtime, safety, and release → clarify the orchestration boundary.

Defer: more macOS automation tools, more write-capable tools, daemonization, auto-execution, more external integrations, more voice/persona layers, more Class D tools.

---

This repo does not primarily need more power right now. It needs better feedback. The most important chain is:

```text
runtime → registry → generated docs → safety validation → release gate
```
