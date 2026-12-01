from pathlib import Path

from orchestrator.worktree import resolve_project_repo


def test_detects_dictophone_prepare(monkeypatch):
    project = Path("workspace/Dictophone-Prepare").resolve()
    assert project.is_dir()
    monkeypatch.delenv("PROJECT_ROOT", raising=False)
    assert resolve_project_repo() == project
