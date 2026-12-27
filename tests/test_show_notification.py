"""show_notification: text is data, never AppleScript source.

Bridget runs this tool without asking, so quoting is the only barrier between
text from a file or web page and `do shell script`. No notification is shown:
subprocess.run is replaced and records the command.
"""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERVER_PATH = ROOT / "mq-mcp" / "server.py"

HOSTILE = 'x" & (do shell script "echo INJECTED") & "'


@pytest.fixture(scope="module")
def server():
    spec = importlib.util.spec_from_file_location("mq_mcp_server_notification", SERVER_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fake_run(server, monkeypatch, returncode=0, stderr=""):
    calls = []

    def run(cmd, **_kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, returncode, "", stderr)

    monkeypatch.setattr(server.subprocess, "run", run)
    return calls


def test_text_never_becomes_script(server, monkeypatch):
    calls = _fake_run(server, monkeypatch)
    assert server.show_notification(HOSTILE, HOSTILE, HOSTILE) == f"Notification sent: {HOSTILE}"
    cut = calls[0].index("--")
    assert calls[0][cut + 1:] == [HOSTILE, HOSTILE, HOSTILE]
    assert not any("INJECTED" in part for part in calls[0][:cut])


def test_osascript_failure_is_reported(server, monkeypatch):
    _fake_run(server, monkeypatch, returncode=1, stderr="execution error (-1743)\n")
    assert server.show_notification("t", "m") == "show_notification failed: execution error (-1743)"
