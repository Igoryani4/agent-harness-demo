import importlib
import os
from pathlib import Path


def test_mcp_url_from_env(monkeypatch):
    monkeypatch.setenv("MCP_URL", "http://custom:9999/sse")
    import orchestrator.mcp_client as mc
    importlib.reload(mc)
    tools = mc.MCPTools()
    assert tools.url == "http://custom:9999/sse"


def test_mcp_url_default(monkeypatch):
    monkeypatch.delenv("MCP_URL", raising=False)
    import orchestrator.mcp_client as mc
    importlib.reload(mc)
    tools = mc.MCPTools()
    assert tools.url == "http://localhost:8000/sse"


def test_sqlite_path_from_env(monkeypatch, tmp_path):
    target = tmp_path / "custom.db"
    monkeypatch.setenv("SQLITE_PATH", str(target))
    import orchestrator.state as st
    importlib.reload(st)
    assert str(st.DB_PATH) == str(target)