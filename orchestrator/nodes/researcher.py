from pathlib import Path

from orchestrator.state import HarnessState


async def researcher_node(state: HarnessState) -> dict:
    worktree = Path(state.get("worktree_path", "")).resolve()
    context = []
    if not worktree.is_dir():
        return {"research_context": context}

    objective_words = [
        word.lower().strip(".,")
        for word in state["objective"].split()
        if len(word) >= 4
    ]
    for path in worktree.rglob("*"):
        if not path.is_file() or path.stat().st_size > 200_000:
            continue
        if any(part.startswith(".") for part in path.relative_to(worktree).parts):
            continue
        if path.suffix not in {".py", ".java", ".kt", ".xml", ".yml", ".yaml", ".md"}:
            continue
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        lower = text.lower()
        matches = sum(word in lower for word in objective_words)
        if matches:
            context.append(str(path.relative_to(worktree)))
        if len(context) >= 20:
            break
    return {"research_context": context}
