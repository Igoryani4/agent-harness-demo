import subprocess
from pathlib import Path

from orchestrator.worktree import create_worktree, remove_worktree


def test_worktree_is_isolated(tmp_path, monkeypatch):
    repo = Path("workspace").resolve()
    monkeypatch.setattr("orchestrator.worktree.REPO", repo)
    worktrees = tmp_path / "worktrees"
    monkeypatch.setattr("orchestrator.worktree.WORKTREES", worktrees)

    path = create_worktree()
    assert Path(path).is_dir()
    assert subprocess.run(
        ["git", "-C", path, "rev-parse", "--is-inside-work-tree"],
        capture_output=True, text=True,
    ).stdout.strip() == "true"

    remove_worktree(path)
    assert not Path(path).exists()
