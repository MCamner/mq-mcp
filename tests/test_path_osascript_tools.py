"""open_terminal, open_repo_terminal and set_wallpaper: a path is never script text.

No window is opened and no wallpaper is changed: subprocess is replaced and
records the command.
"""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERVER_PATH = ROOT / "mq-mcp" / "server.py"

HOSTILE = "a b\" & (do shell script \"echo INJECTED\") & \"$(echo SHELL)'"


@pytest.fixture(scope="module")
def server():
    spec = importlib.util.spec_from_file_location("mq_mcp_server_path_tools", SERVER_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fake(server, monkeypatch, returncode=0, stderr=""):
    calls = []

    def run(cmd, **_kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, returncode, "", stderr)

    monkeypatch.setattr(server.subprocess, "run", run)
    monkeypatch.setattr(server.subprocess, "Popen", run)
    return calls


@pytest.mark.parametrize("name", ["open_terminal", "set_wallpaper"])
def test_path_never_becomes_script(server, monkeypatch, tmp_path, name):
    target = (tmp_path / HOSTILE).resolve()
    target.mkdir()
    calls = _fake(server, monkeypatch)

    assert str(target) in getattr(server, name)(str(target))

    cut = calls[0].index("--")
    assert calls[0][cut + 1:] == [str(target)]
    assert not any("INJECTED" in part for part in calls[0][:cut])


def test_open_terminal_quotes_the_path_for_the_shell(server, monkeypatch, tmp_path):
    """The path passes through a shell too: Terminal types it after `cd`."""
    calls = _fake(server, monkeypatch)
    server.open_terminal(str(tmp_path))
    assert any("quoted form of (item 1 of argv)" in part for part in calls[0])


def test_open_terminal_without_a_path_does_not_cd(server, monkeypatch):
    calls = _fake(server, monkeypatch)
    assert server.open_terminal() == "Opened Terminal."
    assert not any("cd " in part for part in calls[0])


def test_set_wallpaper_uses_the_property_system_events_has(server, monkeypatch, tmp_path):
    """`desktop picture` belongs to Finder; System Events cannot resolve it."""
    calls = _fake(server, monkeypatch)
    server.set_wallpaper(str(tmp_path))
    assert any("picture of every desktop" in part for part in calls[0])


@pytest.mark.parametrize("name", ["open_terminal", "set_wallpaper"])
def test_osascript_failure_is_reported(server, monkeypatch, tmp_path, name):
    _fake(server, monkeypatch, returncode=1, stderr="execution error (-1743)\n")
    assert getattr(server, name)(str(tmp_path)) == f"{name} failed: execution error (-1743)"


def test_open_repo_terminal_passes_the_registered_path_as_data(server, monkeypatch, tmp_path):
    target = tmp_path / HOSTILE
    target.mkdir()
    monkeypatch.setattr(server, "known_local_repos", lambda: {"repo": target})
    calls = _fake(server, monkeypatch)

    assert server.open_repo_terminal("repo") == f"Opened Terminal at repo: {target}"

    cut = calls[0].index("--")
    assert calls[0][cut + 1:] == [str(target)]
    assert not any("INJECTED" in part for part in calls[0][:cut])
    assert any("quoted form of (item 1 of argv)" in part for part in calls[0][:cut])


def test_open_repo_terminal_reports_an_osascript_failure(server, monkeypatch, tmp_path):
    monkeypatch.setattr(server, "known_local_repos", lambda: {"repo": tmp_path})
    _fake(server, monkeypatch, returncode=1, stderr="execution error (-1743)\n")
    assert server.open_repo_terminal("repo") == "open_repo_terminal failed: execution error (-1743)"
