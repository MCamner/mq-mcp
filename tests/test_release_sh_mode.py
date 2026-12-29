"""release.sh obeys `release_mode` in .mq/repo-contract.json.

The script commits, tags and pushes to main. main is protected, so that push is
rejected after the commit and tag already exist locally. It must refuse before
it changes anything, unless the contract says `direct`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

RELEASE_SH = Path(__file__).resolve().parents[1] / "release.sh"

# Stands in for the real gate: records that it ran, then stops the release.
FAKE_GATE = '#!/usr/bin/env bash\ntouch "$(dirname "$0")/../gate-ran"\nexit 1\n'


def _repo(tmp_path: Path, contract: str) -> Path:
    files = {
        "VERSION": "1.0.0\n",
        "README.md": "readme\n",
        "CHANGELOG.md": "## [1.0.1]\n",
        "mq-mcp/pyproject.toml": 'version = "1.0.0"\n',
        "docs/stability.json": "{}\n",
        "docs/tool_contracts.json": "{}\n",
        "scripts/generate_tool_contracts.py": "",
        "scripts/release-check.sh": FAKE_GATE,
        ".mq/repo-contract.json": contract,
    }
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    (tmp_path / "scripts/release-check.sh").chmod(0o755)
    shutil.copy(RELEASE_SH, tmp_path / "release.sh")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    return tmp_path


def _release(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "./release.sh", *args, "1.0.1"], cwd=repo, capture_output=True, text=True, check=False
    )


def _contract(mode: str | None) -> str:
    return json.dumps({"version": "1.0.0"} | ({"release_mode": mode} if mode else {}))


@pytest.mark.parametrize(
    "contract",
    [_contract("pull_request"), _contract("manual"), _contract("typo"), _contract(None), "not json"],
    ids=["pull_request", "manual", "unknown", "missing", "unreadable"],
)
def test_refuses_before_the_gate_unless_direct(tmp_path, contract):
    repo = _repo(tmp_path, contract)
    # An uncommitted edit must survive: the ERR trap runs `git checkout`.
    (repo / "VERSION").write_text("local edit\n")

    result = _release(repo)

    assert result.returncode == 1
    assert "release_mode" in result.stderr
    assert not (repo / "gate-ran").exists()
    assert (repo / "VERSION").read_text() == "local edit\n"


def test_pull_request_mode_names_the_way_to_release(tmp_path):
    result = _release(_repo(tmp_path, _contract("pull_request")))

    assert "mq-agent stack release --repo mq-mcp --version 1.0.1" in result.stderr


def test_direct_mode_reaches_the_gate(tmp_path):
    repo = _repo(tmp_path, _contract("direct"))

    result = _release(repo)

    assert (repo / "gate-ran").exists()
    assert "Release gate failed" in result.stderr


def test_dry_run_is_allowed_in_pull_request_mode(tmp_path):
    repo = _repo(tmp_path, _contract("pull_request"))

    _release(repo, "--dry-run")

    assert (repo / "gate-ran").exists()
