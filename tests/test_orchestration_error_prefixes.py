from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mq-mcp'))
import server


def test_real_server_error_prefixes():
    result = server.validate_orchestration_contract()
    assert '[PASS] Error return prefix pattern is consistent' in result, result


def test_helper_uses_calling_tool_name(monkeypatch):
    def fail(*args, **kwargs):
        raise OSError('unavailable')
    monkeypatch.setattr(server.subprocess, 'run', fail)
    assert server.search_repo('needle') == 'search_repo failed: unavailable'
    assert server.git_diff() == 'git_diff failed: unavailable'
    assert server.git_status() == 'git_status failed: unavailable'


def test_screenshot_error_uses_tool_name(monkeypatch, tmp_path):
    from types import SimpleNamespace
    monkeypatch.setattr(server.subprocess, 'run', lambda *a, **k: SimpleNamespace(returncode=1, stderr='denied'))
    assert server.take_screenshot(str(tmp_path / 'screen.png')) == 'take_screenshot failed: denied'


def test_validator_detects_wrong_tool_prefix_in_dict(monkeypatch):
    original = Path.read_text
    def read_text(path, *args, **kwargs):
        text = original(path, *args, **kwargs)
        if path == server.REPO_ROOT / 'mq-mcp' / 'server.py':
            text += '\n@mcp.tool()\ndef example_tool():\n    return {"error": f"other_tool failed: denied"}\n'
        return text
    monkeypatch.setattr(Path, 'read_text', read_text)
    result = server.validate_orchestration_contract()
    assert 'example_tool:' in result
    assert 'other_tool failed: denied' in result


def test_release_gate_error_uses_tool_name(monkeypatch):
    import release_gate
    def fail(*args, **kwargs):
        raise OSError('unavailable')
    monkeypatch.setattr(release_gate, 'run_release_gate', fail)
    assert server.release_gate_run()['blockers'] == ['release_gate_run failed: unavailable']
