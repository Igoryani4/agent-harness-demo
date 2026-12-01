from typing import TypedDict, Literal
from pathlib import Path
import os

class HarnessState(TypedDict):
    objective: str
    plan: list[str]
    diff: str
    diff_hash: str
    research_context: list[str]
    worktree_path: str
    review_decision: Literal["approve", "reject", ""]
    review_comment: str
    review_findings: list[str]
    apply_ok: bool
    apply_error: str
    test_result: dict
    iterations: int
    max_iterations: int


DB_PATH = Path(os.getenv("SQLITE_PATH", "state/harness.db"))


def initial_state(objective: str, max_iterations: int = 3) -> HarnessState:
    return {
        "objective": objective,
        "plan": [],
        "diff": "",
        "diff_hash": "",
        "research_context": [],
        "worktree_path": "",
        "review_decision": "",
        "review_comment": "",
        "review_findings": [],
        "apply_ok": False,
        "apply_error": "",
        "test_result": {},
        "iterations": 0,
        "max_iterations": max_iterations,
    }