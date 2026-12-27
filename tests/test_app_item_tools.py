"""create_note and set_reminder: report what osascript did, not what was asked.

No real app is touched: subprocess.run is replaced, and the fake records the
command so the tests can prove that text never becomes AppleScript source.
"""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERVER_PATH = ROOT / "mq-mcp" / "server.py"

HOSTILE = 'x\\" & (1+1) --'


@pytest.fixture(scope="module")
def server():
    spec = importlib.util.spec_from_file_location("mq_mcp_server_app_items", SERVER_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def fake_run(server, monkeypatch):
    calls = []

    def install(returncode=0, stderr="", raises=None):
        def run(cmd, **_kwargs):
            calls.append(cmd)
            if raises is not None:
                raise raises
            return subprocess.CompletedProcess(cmd, returncode, "", stderr)

        monkeypatch.setattr(server.subprocess, "run", run)
        return calls

    return install


CASES = [
    ("create_note", ("Title", "Body"), "Note created: Title"),
    ("set_reminder", ("Tea", 5), 'Reminder set: "Tea" in 5 minute(s).'),
]


@pytest.mark.parametrize(("name", "args", "expected"), CASES)
def test_success_is_reported(server, fake_run, name, args, expected):
    fake_run()
    assert getattr(server, name)(*args) == expected


@pytest.mark.parametrize(("name", "args", "_expected"), CASES)
def test_osascript_failure_is_reported(server, fake_run, name, args, _expected):
    fake_run(returncode=1, stderr="Not authorized to send Apple events. (-1743)\n")
    result = getattr(server, name)(*args)
    assert result == f"{name} failed: Not authorized to send Apple events. (-1743)"


@pytest.mark.parametrize(("name", "args", "_expected"), CASES)
def test_timeout_says_the_outcome_is_unknown(server, fake_run, name, args, _expected):
    fake_run(raises=subprocess.TimeoutExpired("osascript", 15))
    result = getattr(server, name)(*args)
    assert result.startswith(f"{name} failed:")
    assert "may still have been created" in result


@pytest.mark.parametrize(
    ("name", "args", "argv"),
    [
        ("create_note", (HOSTILE, HOSTILE), [HOSTILE, HOSTILE]),
        ("set_reminder", (HOSTILE, 5), [HOSTILE, "5"]),
    ],
)
def test_text_is_passed_as_argv_not_as_script(server, fake_run, name, args, argv):
    calls = fake_run()
    getattr(server, name)(*args)
    cut = calls[0].index("--")
    assert calls[0][cut + 1:] == argv
    assert not any("(1+1)" in part for part in calls[0][:cut])
