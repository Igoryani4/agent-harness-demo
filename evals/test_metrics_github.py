import json
from pathlib import Path

from orchestrator.metrics import record_run
from orchestrator.github import create_pr


def test_metrics_record_run(tmp_path, monkeypatch):
    target = tmp_path / "metrics.jsonl"
    monkeypatch.setattr("orchestrator.metrics.METRICS_FILE", target)
    result = {
        "review_decision": "approve",
        "test_result": {"passed": True},
        "iterations": 1,
        "diff": "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-a\n+b\n",
    }
    metric = record_run(result, "fix test", 0)
    assert metric["test_passed"] is True
    assert metric["review_decision"] == "approve"
    assert json.loads(target.read_text().strip())["test_passed"] is True


def test_create_pr_requires_token(monkeypatch, tmp_path):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    result = create_pr(str(tmp_path), "fix/test", "Fix", "Test")
    assert result["created"] is False
    assert "GITHUB_TOKEN" in result["error"]
