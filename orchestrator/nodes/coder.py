from orchestrator.state import HarnessState
from orchestrator.llm import LLM
from pathlib import Path
import hashlib


async def coder_node(state: HarnessState) -> dict:
    llm = LLM()
    worktree = Path(state["worktree_path"])
    objective = state["objective"]
    target = objective.split()[-1].split("/")[-1] if objective.split() else ""
    base = target.replace("Test", "")

    files = []
    allowed_suffixes = {".java", ".py", ".kt", ".ts", ".js", ".xml", ".yml", ".yaml", ".gradle", ".md"}
    project_rules = worktree / "AGENTS.md"
    rules = ""
    if project_rules.is_file():
        rules = project_rules.read_text(errors="replace")[:4000]
        files.append(("AGENTS.md", rules))
    pom = worktree / "pom.xml"
    if pom.is_file():
        pom_xml = pom.read_text(errors="replace")[:4000]
        files.append(("pom.xml", pom_xml))
    java_pom = worktree / "java" / "pom.xml"
    if java_pom.is_file():
        pom_xml = java_pom.read_text(errors="replace")[:4000]
        files.append(("java/pom.xml", pom_xml))
    for name in [target, base]:
        if not name:
            continue
        for path in worktree.rglob("*"):
            if not path.is_file() or path.suffix not in allowed_suffixes:
                continue
            rel = str(path.relative_to(worktree))
            if name not in path.name:
                continue
            content = path.read_text(errors="replace")
            if not any(rel == existing[0] for existing in files):
                files.append((rel, content))
    print(f"[coder] files loaded: {[f for f, _ in files]}")
    print(f"[coder] researcher context: {state.get('research_context', [])}")

    diff = await llm.propose_diff(
        objective=state["objective"],
        plan=state["plan"],
        last_error=(state.get("test_result") or {}).get("output", "")[:2000],
        files=files,
    )

    return {
        "diff": diff,
        "diff_hash": hashlib.sha256(diff.encode("utf-8")).hexdigest(),
        "iterations": state.get("iterations", 0) + 1,
    }
