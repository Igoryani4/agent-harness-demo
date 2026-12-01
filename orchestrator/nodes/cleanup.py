from orchestrator.state import HarnessState
from orchestrator.worktree import remove_worktree


async def cleanup_node(state: HarnessState) -> dict:
    worktree = state.get("worktree_path")
    if worktree:
        remove_worktree(worktree)
    return {"worktree_path": ""}
