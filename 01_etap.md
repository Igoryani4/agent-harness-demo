Ок, забыл про DeepSeek. Вот **конкретно: какие файлы, что менять, как**. Пять точек.

---

### 1. `orchestrator/mcp_client.py` — читать `MCP_URL`

**Сейчас:**
```python
class MCPTools:
    def __init__(self, url: str = "http://localhost:8000/sse"):
        self.url = url
```

**Менять на:**
```python
import os

class MCPTools:
    def __init__(self, url: str | None = None):
        self.url = url or os.getenv("MCP_URL", "http://localhost:8000/sse")
```

**Зачем:** `docker-compose.yml` уже передаёт `MCP_URL=http://mcp-server:8000/sse`, но код его игнорирует. Без этого harness в compose не находит сервер.

---

### 2. `orchestrator/state.py` — читать `SQLITE_PATH`

**Сейчас:**
```python
DB_PATH = Path("state/harness.db")
```

**Менять на:**
```python
import os
DB_PATH = Path(os.getenv("SQLITE_PATH", "state/harness.db"))
```

**Зачем:** то же — compose передаёт `SQLITE_PATH=/app/state/harness.db`, код не читает. В контейнере БД пишется не туда.

**Проверить:** `orchestrator/graph.py` импортирует `DB_PATH` из `state.py` — после правки подхватит автоматически, менять `graph.py` не нужно.

---

### 3. `demo.sh` — не стирать изменения

**Сейчас:**
```bash
#!/usr/bin/env bash
set -e
set -a; source .env; set +a
git -C workspace checkout -- .        # ← СТИРАЕТ ВСЁ
python -m orchestrator.graph "fix failing test in workspace" --yes
```

**Менять на:**
```bash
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
```

**Зачем:** сейчас demo **молча уничтожает** твои правки. После — падает с понятной ошибкой, если workspace грязный. Пользователь сам решает, что делать.

---

### 4. `evals/test_evals.py` — fixture не должна делать `checkout`

**Сейчас:**
```python
@pytest.fixture(autouse=True)
def reset_workspace():
    subprocess.run(
        ["git", "-C", str(Path("workspace").resolve()), "checkout", "--", "."],
        capture_output=True,
    )
    yield
```

**Менять на (stash/pop — не деструктивно):**
```python
@pytest.fixture(autouse=True)
def preserve_workspace():
    """Сохраняет изменения пользователя, не стирая их."""
    ws = str(Path("workspace").resolve())
    stashed = subprocess.run(
        ["git", "-C", ws, "stash", "push", "-u", "-m", "evals-autostash"],
        capture_output=True, text=True,
    )
    had_stash = "No local changes" not in stashed.stdout
    yield
    if had_stash:
        subprocess.run(["git", "-C", ws, "stash", "pop"], capture_output=True)
```

**Зачем:** `checkout -- .` стирает tracked-изменения. `stash push -u` сохраняет **включая untracked**, `stash pop` возвращает. Если тест упал — `stash` остаётся, пользователь восстановит через `git stash list`.

**Важно:** `-u` (untracked) обязателен — иначе untracked-файлы не сохранятся.

---

### 5. Новый файл `evals/test_config.py` — тесты на env vars

```python
import importlib
import os
from pathlib import Path


def test_mcp_url_from_env(monkeypatch):
    monkeypatch.setenv("MCP_URL", "http://custom:9999/sse")
    import orchestrator.mcp_client as mc
    importlib.reload(mc)
    tools = mc.MCPTools()
    assert tools.url == "http://custom:9999/sse"


def test_mcp_url_default(monkeypatch):
    monkeypatch.delenv("MCP_URL", raising=False)
    import orchestrator.mcp_client as mc
    importlib.reload(mc)
    tools = mc.MCPTools()
    assert tools.url == "http://localhost:8000/sse"


def test_sqlite_path_from_env(monkeypatch, tmp_path):
    target = tmp_path / "custom.db"
    monkeypatch.setenv("SQLITE_PATH", str(target))
    import orchestrator.state as st
    importlib.reload(st)
    assert str(st.DB_PATH) == str(target)
```

**Зачем:** без тестов DeepSeek/ты не докажешь, что env реально читается. `importlib.reload` нужен, потому что `DB_PATH` вычисляется на import-времени.

---

### Что НЕ трогать (в этапе 1)

| Файл | Почему не трогать |
|---|---|
| `orchestrator/nodes/applier.py` | `WORKSPACE` жёстко прибит — это нормально, пока нет worktree |
| `server/mcp_server.py` | путь workspace согласован с applier, менять не надо |
| `docker-compose.yml` | env уже передаётся, код теперь его читает |
| `orchestrator/graph.py` | импортирует `DB_PATH`, подхватит правку автоматически |
| Worktree | этап 2, не сейчас — переделка 3 слоёв |

---

### Порядок действий

1. `mcp_client.py` → env `MCP_URL`
2. `state.py` → env `SQLITE_PATH`
3. `demo.sh` → check-clean вместо checkout
4. `evals/test_evals.py` → stash/pop fixture
5. `evals/test_config.py` → новые тесты

После — прогон:
```bash
pytest evals/ -v
./demo.sh        # на чистом workspace — зелёный
# проверка: создать untracked файл в workspace/ → ./demo.sh должен упасть с ERROR
```
?