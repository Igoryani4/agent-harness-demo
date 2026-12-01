import json
import time
from pathlib import Path


METRICS_FILE = Path("state/metrics.jsonl")


def record_run(result: dict, objective: str, started_at: float) -> dict:
    test_result = result.get("test_result") or {}
    metric = {
        "ts": time.time(),
        "objective": objective,
        "duration_ms": int((time.time() - started_at) * 1000),
        "review_decision": result.get("review_decision", ""),
        "test_passed": bool(test_result.get("passed")),
        "iterations": result.get("iterations", 0),
        "diff_lines": len([
            line for line in result.get("diff", "").splitlines()
            if line.startswith(("+", "-")) and not line.startswith(("+++ ", "--- "))
        ]),
    }
    METRICS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with METRICS_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(metric, ensure_ascii=False) + "\n")
    return metric
