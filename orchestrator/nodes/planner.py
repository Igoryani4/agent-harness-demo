from orchestrator.state import HarnessState
from orchestrator.llm import LLM
from orchestrator.worktree import create_worktree


async def planner_node(state: HarnessState) -> dict:
    llm = LLM()
    plan = await llm.plan(state["objective"])
    worktree = state.get("worktree_path") or create_worktree()
    return {"plan": plan, "worktree_path": worktree}