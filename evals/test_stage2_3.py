import hashlib
import asyncio

from orchestrator.nodes.applier import applier_node


def test_diff_hash_rejects_changed_diff(tmp_path, monkeypatch):
    async def run():
        original = "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-a\n+b\n"
        state = {
            "review_decision": "approve",
            "diff": original + "\n",
            "diff_hash": hashlib.sha256(original.encode()).hexdigest(),
            "worktree_path": str(tmp_path),
        }
        return await applier_node(state)

    result = asyncio.run(run())
    assert result["apply_ok"] is False
    assert "changed after review" in result["apply_error"]


def test_absolute_diff_path_is_rejected(tmp_path, monkeypatch):
    diff = "--- /etc/passwd\n+++ /etc/passwd\n@@ -1 +1 @@\n-a\n+b\n"
    async def run():
        state = {
            "review_decision": "approve",
            "diff": diff,
            "diff_hash": hashlib.sha256(diff.encode()).hexdigest(),
            "worktree_path": str(tmp_path),
        }
        return await applier_node(state)

    result = asyncio.run(run())
    assert result["apply_ok"] is False
