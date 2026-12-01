# Agent Harness Demo

Многоагентный coding harness для подготовки, проверки и безопасного применения
изменений в реальных проектах.

Harness связывает LangGraph, MCP-tools, Git worktree, Docker sandbox,
человеческое подтверждение, SQLite checkpoint и eval-наборы.

## Архитектура

```text
planner
  -> researcher
  -> coder
  -> reviewer
  -> applier
  -> tester
  -> finalizer
  -> cleanup
```

- **Planner** создаёт план и отдельный Git worktree.
- **Researcher** собирает релевантный контекст проекта.
- **Coder** предлагает unified diff, но не изменяет файлы напрямую.
- **Reviewer** проверяет diff и возвращает решение с structured findings.
- **Applier** применяет только одобренный diff внутри worktree.
- **Tester** запускает тесты или compile-проверку в изолированном Docker-контейнере.
- **Finalizer** переносит успешный diff в основной репозиторий.
- **Cleanup** удаляет временный worktree при stop, reject или ошибке.

Human-in-the-loop gate остановит граф перед применением изменений.

## Основные возможности

### Изоляция задач

- Отдельный Git worktree создаётся для каждой задачи.
- Основной workspace не изменяется до прохождения тестов.
- Временные worktree удаляются после успешной финализации или остановки.
- Поддерживается вложенный Git-репозиторий внутри `workspace/`.

### Контекст проекта

- Поиск контекста по Java, Python, Kotlin, JavaScript, XML, YAML и Markdown.
- Загрузка проектных правил из `AGENTS.md`.
- Загрузка Maven-конфигурации для Java-проектов.
- Researcher собирает файлы, связанные с objective.

### Безопасность

- Coder не имеет прямого write-tool.
- Diff проверяется на опасные операции и no-op изменения.
- Запрещено изменение тестовых файлов.
- Проверяются относительные пути и traversal через `..`.
- SHA-256 хеш diff блокирует применение изменённого после review патча.
- MCP `read_file` ограничивает чтение workspace.
- `git_diff` работает только с repository root.
- Тесты запускаются с `--network=none`, `--read-only` и ограничениями ресурсов.

### Тестирование

- Java-проекты определяются через `pom.xml`.
- Python-проекты запускают обнаруженные pytest-тесты.
- Для Python-проекта без тестов выполняется `compileall`.
- Результат теста и длительность сохраняются в состоянии и metrics-файле.

### Состояние и наблюдаемость

- `AsyncSqliteSaver` сохраняет checkpoint LangGraph-графа.
- MCP tool calls сохраняются в `traces/tool_calls.jsonl`.
- Run-метрики сохраняются в `state/metrics.jsonl`.
- GitHub Actions запускает evals для push и pull request.
- CI публикует traces и metrics как артефакты.

### GitHub-интеграция

Модуль [orchestrator/github.py](./orchestrator/github.py) поддерживает:

- создание ветки;
- commit изменений;
- push в origin;
- создание GitHub Pull Request через `gh`;
- обязательное наличие `GITHUB_TOKEN`.

Автоматический merge не выполняется.

## Реальный проект: Dictophone-Prepare

В [workspace/Dictophone-Prepare](./workspace/Dictophone-Prepare/) адаптирован
Python/Docker-проект:

- Source-корень: `docker/src`;
- Зависимости: `docker/requirements.txt`;
- Сборка: `docker/Dockerfile`;
- Docker Compose: `docker/docker-compose.yml`;
- Точка входа: `docker/src/DictPrepare.py`;
- Локальных pytest-тестов в копии проекта не обнаружено.
- Если тесты отсутствуют, используется compile-проверка всех Python-файлов.

Проект не содержит тестового oracle для автоматического coding-fix.
Для полноценного agent-eval следует добавить pytest-тесты или unit-кейсы.

## Конфигурация

```bash
export MCP_URL=http://localhost:8000/sse
export SQLITE_PATH=state/harness.db
export PROJECT_ROOT=/absolute/path/to/project
export LLM_PROVIDER=ollama
export OLLAMA_BASE_URL=http://localhost:11434
export OLLAMA_MODEL=qwen2.5-coder:1.5b
```

Поддерживаются LLM Ollama и детерминированный fallback без ключей.

Для GitHub PR:

```bash
export GITHUB_TOKEN=...
```

Не добавляйте `.env`, credentials, private keys и токены в workspace или код.

## Запуск

### Локальный MCP-сервер

```bash
python server/mcp_server.py
```

### End-to-end harness

```bash
./demo.sh
```

Для автоматического подтверждения:

```bash
python -m orchestrator.graph "fix failing test in workspace" --yes
```

### HTTP Approval UI

Вместо CLI-подтверждения можно подтверждать изменения через HTTP-эндпоинты.
Запусти граф (без `--yes`) — он остановится на review и напечатает `thread_id`,
затем подними approval-сервер:

```bash
uvicorn orchestrator.approval:app --host 0.0.0.0 --port 8001
```

Посмотреть diff и подтвердить/отклонить:

```bash
curl http://localhost:8001/approvals/<thread_id>
curl -X POST http://localhost:8001/approvals/<thread_id> \
  -H "Content-Type: application/json" \
  -d '{"decision": "approve"}'
```

### Evals

```bash
pytest evals/ -v
```

Последний набор содержит проверки конфигурации, worktree, safety, reviewer,
исследователя, metrics и GitHub-интеграции.

### Docker-образы для sandbox

```bash
docker build -t harness-sandbox:latest ./sandbox
docker build -t harness-java-sandbox:latest -f sandbox/java.Dockerfile sandbox/
```

### Docker Compose

```bash
docker compose up -d
docker compose ps
```

## Контракты многоагентной системы

| Роль | Разрешено | Запрещено |
|---|---|---|
| Planner | Планировать задачу и создавать worktree | Менять файлы |
| Researcher | Читать и собирать контекст | Предлагать patch |
| Coder | Предлагать unified diff | Применять изменения |
| Reviewer | Решать approve/reject и формировать findings | Изменять diff |
| Applier | Применять одобренный diff в worktree | Изменять основной workspace |
| Tester | Запускать изолированные проверки | Менять исходники |
| Finalizer | Переносить только прошедший тесты diff | Переносить rejected/failing diff |

## Этапы реализации

- [IMPLEMENTATION_STATUS.md](./IMPLEMENTATION_STATUS.md) — статус всех этапов.
- [Implementation_plan.md](./Implementation_plan.md) — исходный план.
- [Plan_multi_agents.md](./Plan_multi_agents.md) — многоагентная схема.
- [Next_steps.md](./Next_steps.md) — варианты enterprise-интеграции.
