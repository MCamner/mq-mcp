"""An OpenAI API error must end the turn with one readable line, not a traceback.

Regression: with the account out of credits, the 429 escaped run_turn inside
the MCP task groups, ended the chat session and printed an ExceptionGroup.
"""

import builtins
import importlib.util
import sys
import types
from pathlib import Path
from typing import Any

import httpx
import openai
import pytest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE_PATH = ROOT / "mq-mcp" / "bridge.py"
sys.path.insert(0, str(ROOT / "mq-mcp"))

# Python >= 3.11 (mq-mcp/pyproject.toml); root ruff config has no target.
ExceptionGroup = builtins.ExceptionGroup

_REQ = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")


@pytest.fixture()
def bridge():
    mcp_stub: Any = types.ModuleType("mcp")
    mcp_stub.ClientSession = object
    mcp_stub.StdioServerParameters = object
    sys.modules.setdefault("mcp", mcp_stub)
    sys.modules.setdefault("mcp.client", types.ModuleType("mcp.client"))
    stdio: Any = types.ModuleType("mcp.client.stdio")
    stdio.stdio_client = object
    sys.modules.setdefault("mcp.client.stdio", stdio)
    spec = importlib.util.spec_from_file_location("mq_mcp_bridge_apierr", BRIDGE_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _status(cls, status, body):
    return cls("err", response=httpx.Response(status, request=_REQ), body=body)


def test_out_of_credits_says_so(bridge):
    exc = _status(openai.RateLimitError, 429, {
        "message": "You have no credits remaining.",
        "type": "insufficient_quota", "code": "credit_balance_exhausted",
    })
    text = bridge.describe_api_error(exc)
    assert "krediter" in text and "billing" in text


def test_plain_rate_limit_says_wait(bridge):
    exc = _status(openai.RateLimitError, 429, {"message": "slow down", "type": "requests"})
    assert "429" in bridge.describe_api_error(exc)


def test_rejected_key(bridge):
    exc = _status(openai.AuthenticationError, 401, {"message": "bad key"})
    assert "nyckel" in bridge.describe_api_error(exc)


def test_connection_error(bridge):
    exc = openai.APIConnectionError(request=_REQ)
    assert "nå OpenAI" in bridge.describe_api_error(exc)


def test_api_error_found_inside_nested_exception_groups(bridge):
    inner = _status(openai.RateLimitError, 429, {"message": "x"})
    group = ExceptionGroup("outer", [ExceptionGroup("inner", [inner])])
    assert bridge.find_api_error(group) is inner


def test_unrelated_errors_are_not_api_errors(bridge):
    assert bridge.find_api_error(ExceptionGroup("g", [ValueError("x")])) is None
    assert bridge.find_api_error(ValueError("x")) is None
