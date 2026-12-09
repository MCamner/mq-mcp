"""Profiles must stay within their safety-class ceiling, enforced in CI.

validate_orchestration_contract() holds the per-profile ceiling (MAX_CLASS:
codex and claude-desktop are A/B, read-only is A, and so on), but it only runs
when someone calls the tool. Without this test a Class C or D tool could be
added back to a restricted profile and CI would stay green. #113 removed
mq_route_shadow and mq_feedback_run from codex and claude-desktop by hand.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mq-mcp"))

import server  # noqa: E402

CEILING_MARKER = "is restricted to Class"


def _ceiling_failures() -> list[str]:
    out = server.validate_orchestration_contract()
    return [block for block in out.split("[FAIL]") if CEILING_MARKER in block]


def test_profiles_stay_within_their_class_ceiling() -> None:
    assert _ceiling_failures() == []


def test_ceiling_check_catches_a_class_c_tool(tmp_path, monkeypatch) -> None:
    contracts = json.loads((ROOT / "docs" / "tool_contracts.json").read_text(encoding="utf-8"))
    class_c = next(t["name"] for t in contracts["tools"] if t.get("class") == "C")

    real_read_text = Path.read_text
    codex_path = (ROOT / "profiles" / "codex.json").resolve()

    def read_text_with_class_c(self: Path, *args, **kwargs) -> str:
        text = real_read_text(self, *args, **kwargs)
        if self.resolve() == codex_path:
            profile = json.loads(text)
            profile["recommended_tools"].append(class_c)
            return json.dumps(profile)
        return text

    monkeypatch.setattr(Path, "read_text", read_text_with_class_c)
    failures = _ceiling_failures()
    assert any("codex.json" in f and class_c in f for f in failures), failures
