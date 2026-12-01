"""HTTP Approval UI — заменяет CLI-подтверждение (input) на approve/reject эндпоинты.

Граф останавливается на human-in-the-loop gate (см. reviewer_node) и сохраняет
состояние в SQLite. Этот сервер читает pending-approval и возобновляет граф.

Запуск:
    uvicorn orchestrator.approval:app --host 0.0.0.0 --port 8001

Использование:
    GET  /approvals/{thread_id}                 — посмотреть diff для подтверждения
    POST /approvals/{thread_id}                 — body: {"decision": "approve"|"reject"}
"""
import time
from contextlib import asynccontextmanager

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from orchestrator.graph import build_graph
from orchestrator.metrics import record_run
from orchestrator.state import DB_PATH


@asynccontextmanager
async def lifespan(app: Starlette):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with AsyncSqliteSaver.from_conn_string(str(DB_PATH)) as checkpointer:
        await checkpointer.setup()
        app.state.checkpointer = checkpointer
        app.state.graph = build_graph(checkpointer)
        yield


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _pending_interrupts(snapshot) -> list:
    """Возвращает значения pending-interrupt из снапшота состояния."""
    values = []
    for task in getattr(snapshot, "tasks", ()) or ():
        for interrupt in getattr(task, "interrupts", ()) or ():
            values.append(interrupt.value)
    return values


async def get_approval(request: Request):
    thread_id = request.path_params["thread_id"]
    snapshot = await request.app.state.graph.aget_state(_config(thread_id))
    pending = _pending_interrupts(snapshot)
    if not pending:
        return JSONResponse({"detail": "no pending approval for this thread"}, status_code=404)
    value = pending[0] or {}
    return JSONResponse({
        "thread_id": thread_id,
        "pending": True,
        "question": value.get("question"),
        "llm_comment": value.get("llm_comment"),
        "diff": value.get("diff"),
    })


async def resolve_approval(request: Request):
    thread_id = request.path_params["thread_id"]
    config = _config(thread_id)
    snapshot = await request.app.state.graph.aget_state(config)
    if not _pending_interrupts(snapshot):
        return JSONResponse({"detail": "no pending approval for this thread"}, status_code=404)

    decision = (await request.json()).get("decision")
    if decision not in ("approve", "reject"):
        return JSONResponse({"detail": "decision must be approve or reject"}, status_code=422)

    approve = decision == "approve"
    started_at = time.time()
    result = await request.app.state.graph.ainvoke(Command(resume=approve), config)

    objective = (snapshot.values or {}).get("objective", "")
    record_run(result, objective, started_at)

    return JSONResponse({
        "thread_id": thread_id,
        "resumed": True,
        "review_decision": result.get("review_decision"),
        "apply_ok": result.get("apply_ok"),
        "test_result": result.get("test_result"),
    })


app = Starlette(
    routes=[
        Route("/approvals/{thread_id}", get_approval, methods=["GET"]),
        Route("/approvals/{thread_id}", resolve_approval, methods=["POST"]),
    ],
    lifespan=lifespan,
)
