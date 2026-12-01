from orchestrator.state import HarnessState
import os
import subprocess
import time


async def tester_node(state: HarnessState) -> dict:
    if not state.get("apply_ok"):
        # Если diff не применился — тесты гонять бессмысленно.
        return {"test_result": {"passed": False, "failed": -1, "output": "diff not applied"}}

    worktree = state.get("worktree_path")
    started = time.monotonic()
    java_pom = os.path.join(worktree, "java", "pom.xml")
    if os.path.exists(java_pom):
        cmd = [
            "docker", "run", "--rm", "--network=none", "--read-only",
            "--tmpfs", "/tmp:rw,exec,size=512m",
            "-v", f"{worktree}:/workspace:ro",
            "harness-java-sandbox:latest", "java",
        ]
    else:
        test_files = []
        for root, _, files in os.walk(worktree):
            if "/.git/" in root or "/.venv/" in root:
                continue
            for name in files:
                if name.startswith("test_") or name.endswith("_test.py"):
                    test_files.append(os.path.join(root, name))
        if test_files:
            cmd = [
                "docker", "run", "--rm", "--network=none", "--read-only",
                "--tmpfs", "/tmp:size=64m", "--memory=512m", "--cpus=1",
                "-v", f"{worktree}:/workspace:ro",
                "harness-sandbox:latest",
                "python", "-m", "pytest", "/workspace", "-q", "--maxfail=1",
            ]
        else:
            source_dir = os.path.join(worktree, "docker", "src")
            if not os.path.isdir(source_dir):
                source_dir = worktree
            cmd = [
                "docker", "run", "--rm", "--network=none", "--read-only",
                "--tmpfs", "/tmp:size=64m", "--memory=512m", "--cpus=1",
                "-v", f"{worktree}:/workspace:ro",
                "harness-sandbox:latest",
                "python", "-m", "compileall", "-q", source_dir.replace(worktree, "/workspace"),
            ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        output = (proc.stdout + proc.stderr)[-6000:]
        result = {
            "passed": proc.returncode == 0,
            "failed": 0 if proc.returncode == 0 else 1,
            "output": output,
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
    except subprocess.TimeoutExpired as exc:
        result = {
            "passed": False,
            "failed": -1,
            "output": f"TIMEOUT: {exc}",
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
    return {"test_result": result}