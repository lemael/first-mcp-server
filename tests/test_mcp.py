"""Tests du protocole MCP et des outils de démo."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security.token import get_token
from app.services.mcp import (
    InvalidParamsError,
    call_tool,
    initialize,
    list_prompts,
    list_resources,
    list_tools,
    read_resource,
    server_discover,
)


def test_server_discover():
    result = server_discover({})
    assert result["supportedVersions"] == ["2026-07-28"]
    assert result["serverInfo"]["name"] == "my-mcp-server"


@pytest.mark.parametrize("requested, expected", [
    ("2025-06-18", "2025-06-18"),
    ("1999-01-01", "2025-11-25"),
])
def test_initialize_version(requested, expected):
    assert initialize({"protocolVersion": requested})["protocolVersion"] == expected


def test_list_tools_returns_all_tools_in_one_page():
    result = list_tools()
    names = [tool["name"] for tool in result["tools"]]
    assert names == ["get_current_time", "add_numbers", "echo", "concat_strings",
                     "list_kategorien", "list_buchungen", "add_buchung"]
    assert "nextCursor" not in result


def test_every_tool_has_an_implementation():
    from app.services.mcp.tools import TOOL_IMPLEMENTATIONS, TOOLS
    assert {t["name"] for t in TOOLS} == set(TOOL_IMPLEMENTATIONS)


def test_add_numbers():
    result = call_tool({"name": "add_numbers", "arguments": {"a": 2, "b": 3}})
    assert result["structuredContent"] == {"sum": 5}


def test_concat_strings():
    result = call_tool({"name": "concat_strings",
                        "arguments": {"parts": ["a", "b"], "separator": "-"}})
    assert result["structuredContent"] == {"result": "a-b", "length": 3}


def test_invalid_arguments_return_is_error():
    result = call_tool({"name": "add_numbers", "arguments": {"a": "2"}})
    assert result["isError"] is True


def test_unknown_tool_raises():
    with pytest.raises(InvalidParamsError):
        call_tool({"name": "nope", "arguments": {}})


def test_pagination_of_resources_and_invalid_cursor():
    first = list_resources()
    second = list_resources({"cursor": first["nextCursor"]})
    assert len(first["resources"]) == 2 and len(second["resources"]) == 2
    with pytest.raises(InvalidParamsError):
        list_prompts({"cursor": "invalid"})


def test_read_resource():
    result = read_resource({"uri": "file:///project/requirements.txt"})
    assert "fastapi" in result["contents"][0]["text"]


def test_read_resource_outside_catalogue_is_refused():
    with pytest.raises(InvalidParamsError):
        read_resource({"uri": "file:///project/.env"})


@pytest.fixture
def client():
    app.dependency_overrides[get_token] = lambda: {"active": True}
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_http_tools_call(client):
    response = client.post("/api/mcp", json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "add_numbers", "arguments": {"a": 2, "b": 3}},
    })
    assert response.status_code == 200
    assert response.json()["result"]["structuredContent"] == {"sum": 5}


def test_http_requires_token():
    response = TestClient(app).post("/api/mcp", json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {},
    })
    assert response.status_code == 401
