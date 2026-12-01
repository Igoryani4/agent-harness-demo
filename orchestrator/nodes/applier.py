import subprocess
from pathlib import Path
import hashlib

from orchestrator.state import HarnessState


STATE_DIR = Path("state").resolve()


async def applier_node(state: HarnessState) -> dict:
    """Применяет diff только во временный worktree."""
    if state.get("review_decision") != "approve":
        return {"apply_ok": False, "apply_error": "not approved"}

    worktree = Path(state.get("worktree_path", "")).resolve()
    if not worktree or not worktree.is_dir():
        return {"apply_ok": False, "apply_error": "worktree unavailable"}

    diff = state["diff"]

    if not diff.strip():
        return {"apply_ok": False, "apply_error": "empty diff"}

    current_hash = hashlib.sha256(diff.encode("utf-8")).hexdigest()
    approved_hash = state.get("diff_hash", "")
    if approved_hash and current_hash != approved_hash:
        return {"apply_ok": False, "apply_error": "diff changed after review"}

    for line in diff.splitlines():
        if not line.startswith(("--- ", "+++ ")):
            continue
        path = line.split(" ", 1)[1]
        if path.startswith(("/", "a/", "b/")):
            path = path.lstrip("ab/")
        if line.split(" ", 1)[1].startswith("/") or ".." in Path(path).parts:
            return {"apply_ok": False, "apply_error": "unsafe diff path"}
        if "/test/" in path or path.startswith("test") or "Test.java" in path:
            return {"apply_ok": False, "apply_error": "diff modifies test files"}

    # Защита от no-op: - и + строки идентичны
    minus = [l[1:].strip() for l in diff.splitlines()
             if l.startswith("-") and not l.startswith("---")]
    plus = [l[1:].strip() for l in diff.splitlines()
            if l.startswith("+") and not l.startswith("+++")]
    if minus and plus and minus == plus:
        return {"apply_ok": False, "apply_error": "no-op diff: minus == plus"}

    # Только теперь пишем патч и пробуем применить
    diff_path = STATE_DIR / "pending.patch"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(diff, encoding="utf-8")

    check = subprocess.run(
        ["git", "-C", str(worktree), "apply", "--check", str(diff_path)],
        capture_output=True, text=True,
    )
    if check.returncode != 0:
        return {"apply_ok": False, "apply_error": check.stderr[-2000:]}

    apply = subprocess.run(
        ["git", "-C", str(worktree), "apply", str(diff_path)],
        capture_output=True, text=True,
    )
    ok = apply.returncode == 0
    return {
        "apply_ok": ok,
        "apply_error": "" if ok else apply.stderr[-2000:],
    }