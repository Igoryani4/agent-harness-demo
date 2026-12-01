import shutil
import subprocess
import uuid
import os
from pathlib import Path


def resolve_project_repo() -> Path:
    configured = os.getenv("PROJECT_ROOT")
    if configured:
        return Path(configured).resolve()

    workspace = Path("workspace").resolve()
    nested_repos = []
    for candidate in workspace.rglob(".git"):
        if candidate.is_dir():
            nested_repos.append(candidate.parent)
    if nested_repos:
        return max(nested_repos, key=lambda path: len(path.parts))
    return workspace


REPO = resolve_project_repo()
WORKTREES = Path("state/worktrees").resolve()


def create_worktree() -> str:
    WORKTREES.mkdir(parents=True, exist_ok=True)
    path = WORKTREES / f"task-{uuid.uuid4().hex}"
    repo = resolve_project_repo()
    result = subprocess.run(
        ["git", "-C", str(repo), "worktree", "add", "--detach", str(path), "HEAD"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return str(path)


def remove_worktree(path: str) -> None:
    if not path:
        return
    repo = resolve_project_repo()
    subprocess.run(
        ["git", "-C", str(repo), "worktree", "remove", "--force", path],
        capture_output=True, text=True,
    )
    shutil.rmtree(path, ignore_errors=True)
