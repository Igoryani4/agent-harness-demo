import subprocess
from pathlib import Path

from orchestrator.state import HarnessState
from orchestrator.worktree import resolve_project_repo, remove_worktree


async def finalizer_node(state: HarnessState) -> dict:
    worktree = state.get("worktree_path")
    if not worktree or not state.get("test_result", {}).get("passed"):
        return {"apply_error": "cannot finalize"}

    diff = subprocess.run(
        ["git", "-C", worktree, "diff", "--binary", "--no-ext-diff", "HEAD", "--"],
        capture_output=True, text=True,
    )
    if diff.returncode != 0 or not diff.stdout:
        remove_worktree(worktree)
        return {"apply_error": diff.stderr or "empty worktree diff"}

    patch = Path("state") / "approved.patch"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text(diff.stdout, encoding="utf-8")
    repo = resolve_project_repo()

    check = subprocess.run(
        ["git", "-C", str(repo), "apply", "--check", str(patch)],
        capture_output=True, text=True,
    )
    if check.returncode != 0:
        return {"apply_error": check.stderr[-2000:], "apply_ok": False}

    applied = subprocess.run(
        ["git", "-C", str(repo), "apply", str(patch)],
        capture_output=True, text=True,
    )
    if applied.returncode != 0:
        return {"apply_error": applied.stderr[-2000:], "apply_ok": False}

    remove_worktree(worktree)
    return {"apply_ok": True, "apply_error": "", "worktree_path": ""}
