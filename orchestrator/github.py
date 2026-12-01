import os
import subprocess


def create_pr(repo: str, branch: str, title: str, body: str) -> dict:
    if not os.getenv("GITHUB_TOKEN"):
        return {"created": False, "error": "GITHUB_TOKEN is required"}
    if not branch or not branch.replace("-", "").replace("_", "").replace("/", "").isalnum():
        return {"created": False, "error": "unsafe branch name"}

    token_env = os.environ.copy()
    current = subprocess.run(
        ["git", "-C", repo, "status", "--porcelain"],
        capture_output=True, text=True,
    )
    if not current.stdout.strip():
        return {"created": False, "error": "no changes to publish"}

    branch_result = subprocess.run(
        ["git", "-C", repo, "switch", "-c", branch],
        capture_output=True, text=True,
        env=token_env,
    )
    if branch_result.returncode != 0:
        return {"created": False, "error": branch_result.stderr[-2000:]}

    subprocess.run(["git", "-C", repo, "add", "-A"], capture_output=True, text=True)
    commit = subprocess.run(
        ["git", "-C", repo, "commit", "-m", title],
        capture_output=True, text=True,
    )
    if commit.returncode != 0:
        return {"created": False, "error": commit.stderr[-2000:]}

    pushed = subprocess.run(
        ["git", "-C", repo, "push", "-u", "origin", branch],
        capture_output=True, text=True,
        env=token_env,
    )
    if pushed.returncode != 0:
        return {"created": False, "error": pushed.stderr[-2000:]}

    pr = subprocess.run(
        ["gh", "pr", "create", "--title", title, "--body", body],
        cwd=repo,
        capture_output=True, text=True,
        env=token_env,
    )
    return {
        "created": pr.returncode == 0,
        "url": pr.stdout.strip(),
        "error": pr.stderr[-2000:] if pr.returncode != 0 else "",
    }
