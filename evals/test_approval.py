import asyncio
import subprocess
from pathlib import Path

from starlette.testclient import TestClient
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from orchestrator.graph import build_graph
from orchestrator.state import initial_state


def _make_broken_repo(root: Path) -> None:
    """Создаёт изолированный git-репозиторий со сломанным app.py."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "app.py").write_text(
        "def add(a, b):\n    return a - b  # Намеренная ошибка\n", encoding="utf-8"
    )
    tests = root / "tests"
    tests.mkdir()
    (tests / "test_app.py").write_text(
        "from app import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "broken state"], check=True)


def _pause_run(db_path: Path, thread_id: str, max_iterations: int) -> dict:
    async def go():
        async with AsyncSqliteSaver.from_conn_string(str(db_path)) as cp:
            await cp.setup()
            graph = build_graph(cp)
            cfg = {"configurable": {"thread_id": thread_id}}
            return await graph.ainvoke(
                initial_state("fix failing test in workspace", max_iterations), cfg
            )

    return asyncio.run(go())


def _setup(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "fallback")
    repo = tmp_path / "repo"
    _make_broken_repo(repo)
    monkeypatch.setenv("PROJECT_ROOT", str(repo))

    import orchestrator.worktree as wt
    monkeypatch.setattr(wt, "WORKTREES", tmp_path / "worktrees")

    import orchestrator.metrics as metrics
    monkeypatch.setattr(metrics, "METRICS_FILE", tmp_path / "metrics.jsonl")

    import orchestrator.approval as approval
    db_path = tmp_path / "approval.db"
    monkeypatch.setattr(approval, "DB_PATH", db_path)

    return approval, db_path


def test_approval_ui_reject_flow(tmp_path, monkeypatch):
    approval, db_path = _setup(tmp_path, monkeypatch)
    thread_id = "approval-reject-1"

    result = _pause_run(db_path, thread_id, max_iterations=1)
    assert result.get("__interrupt__"), "график должен остановиться на review"

    with TestClient(approval.app) as client:
        got = client.get(f"/approvals/{thread_id}")
        assert got.status_code == 200
        body = got.json()
        assert body["pending"] is True
        assert "return a - b" in body["diff"]

        posted = client.post(f"/approvals/{thread_id}", json={"decision": "reject"})
        assert posted.status_code == 200
        assert posted.json()["review_decision"] == "reject"

        # approval уже обработан — pending отсутствует
        assert client.get(f"/approvals/{thread_id}").status_code == 404


def test_approval_ui_approve_flow(tmp_path, monkeypatch):
    approval, db_path = _setup(tmp_path, monkeypatch)
    thread_id = "approval-approve-1"

    result = _pause_run(db_path, thread_id, max_iterations=2)
    assert result.get("__interrupt__")

    with TestClient(approval.app) as client:
        got = client.get(f"/approvals/{thread_id}")
        assert got.status_code == 200
        assert "return a - b" in got.json()["diff"]

        posted = client.post(f"/approvals/{thread_id}", json={"decision": "approve"})
        assert posted.status_code == 200
        body = posted.json()
        assert body["review_decision"] == "approve"
        assert body["test_result"]["passed"] is True
