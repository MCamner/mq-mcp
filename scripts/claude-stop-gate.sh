#!/usr/bin/env bash
# Claude Code Stop hook: run the test suite before Claude ends its turn.
#
# Wired in .claude/settings.json under hooks.Stop. When Claude is about to stop,
# this runs the pytest suite if Python code or tests changed. Red exits 2,
# which keeps Claude working and hands it the failure output; green exits 0.
# The point is that the deterministic gate runs every turn, not when someone
# remembers it.
#
# Skips, so that a turn that changed no code costs nothing:
#   - no changed *.py, tests/ or mq-mcp/pyproject.toml / uv.lock in the tree
#   - the same changes already passed (fingerprint of the diff is cached)
#   - MQ_STOP_GATE=0 in the environment
#
# Loop guard: after MAX_BLOCKS consecutive red runs in one session it lets
# Claude stop and tells the user instead, so an environment failure (no uv,
# network) cannot trap the session.
#
# The suite takes ~16s. Note that it tests the whole working tree, including
# changes another session made.

set -uo pipefail

MAX_BLOCKS=3
[[ "${MQ_STOP_GATE:-1}" == "0" ]] && exit 0

input="$(cat)"
read_field() {
  printf '%s' "$input" | python3 -c \
    'import json,sys; v=json.load(sys.stdin).get(sys.argv[1], ""); print(str(v).lower())' \
    "$1" 2>/dev/null
}
session_id="$(read_field session_id)"
stop_hook_active="$(read_field stop_hook_active)"

root="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$root" || exit 0

paths=('*.py' 'tests/' 'mq-mcp/pyproject.toml' 'mq-mcp/uv.lock')
changed="$(git status --porcelain -- "${paths[@]}" 2>/dev/null)"
[[ -z "$changed" ]] && exit 0

state_dir="${TMPDIR:-/tmp}/mq-mcp-stop-gate/$(printf '%s' "$root" | shasum | cut -c1-12)"
mkdir -p "$state_dir"
blocks_file="$state_dir/blocks-${session_id:-none}"

# Fingerprint: tracked diff plus the content of untracked files in scope.
fingerprint="$(
  {
    git diff HEAD -- "${paths[@]}"
    git ls-files --others --exclude-standard -z -- "${paths[@]}" | xargs -0 cat 2>/dev/null
  } | shasum | cut -d' ' -f1
)"
if [[ -f "$state_dir/last-green" && "$(cat "$state_dir/last-green")" == "$fingerprint" ]]; then
  exit 0
fi

blocks="$(cat "$blocks_file" 2>/dev/null || echo 0)"
if [[ "$stop_hook_active" == "true" && "$blocks" -ge "$MAX_BLOCKS" ]]; then
  rm -f "$blocks_file"
  printf '{"systemMessage": "mq-mcp stop gate: tests still red after %s attempts; stopping anyway. Run: uv --directory mq-mcp run pytest ../tests/ -q"}\n' "$MAX_BLOCKS"
  exit 0
fi

output="$(env -u VIRTUAL_ENV uv --directory mq-mcp run pytest ../tests/ -q --maxfail=5 -p no:cacheprovider 2>&1)"
status=$?

if [[ $status -eq 0 ]]; then
  printf '%s' "$fingerprint" > "$state_dir/last-green"
  rm -f "$blocks_file"
  exit 0
fi

echo $((blocks + 1)) > "$blocks_file"
{
  echo "mq-mcp stop gate: the test suite is red (pytest exit $status). Fix it before finishing."
  echo "Command: uv --directory mq-mcp run pytest ../tests/ -q"
  echo
  printf '%s\n' "$output" | tail -40
} >&2
exit 2
