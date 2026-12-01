#!/usr/bin/env bash
set -e
set -a; source .env; set +a

# Требуем чистый workspace, но НЕ стираем сами
if ! git -C workspace diff --quiet || [ -n "$(git -C workspace status --porcelain)" ]; then
    echo "ERROR: workspace/ has uncommitted changes. Commit or stash first." >&2
    git -C workspace status --short >&2
    exit 1
fi

python -m orchestrator.graph "fix failing test in workspace" --yes