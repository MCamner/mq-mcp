## Local Extension

Repo-local additions for `mq-mcp`, layered on the canonical MQ contract above.
They add; they do not replace. Source: `.mq/agents-local-extension.md`.
Regenerate with:

```bash
python3 "$MQ_OBSIDIAN_DIR"/scripts/generate-agents-md.py --repo mq-mcp \
  --extension .mq/agents-local-extension.md --out AGENTS.md
```

### Tests And Gates

Run from the repo root. Tests run inside the `mq-mcp/` uv project:

```bash
uv --directory mq-mcp run pytest ../tests/ -q
./scripts/validate.sh
./scripts/check-tool-contracts.sh
./scripts/check-skills.sh
./release-check.sh
```

Use the root `./release-check.sh` for a readiness verdict; it is read-only and
conforms to `repo_release_check.v1`. `scripts/release-check.sh` is a different
script that exports the tool registry, which is a write.
