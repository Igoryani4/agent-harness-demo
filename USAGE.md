# Команды работы с Agent Harness

Этот документ описывает запуск harness, настройку проекта,
подтверждение изменений, тестирование и диагностику.

## Требования

- Python 3.11+
- Docker
- Git
- MCP-серверные зависимости проекта
- Для live-LLM: Ollama или совместимый настройке провайдер

Установить Python-зависимости:

```bash
pip install -e ".[dev]"
pip install fastmcp langgraph langchain-ollama langchain-core langchain
```

## Переменные окружения

Основные переменные:

```bash
export MCP_URL=http://localhost:8000/sse
export SQLITE_PATH=state/harness.db
export PROJECT_ROOT="$PWD/workspace/Dictophone-Prepare"
```

Для Ollama:

```bash
export LLM_PROVIDER=ollama
export OLLAMA_BASE_URL=http://localhost:11434
export OLLAMA_MODEL=qwen2.5-coder:1.5b
```

Для fallback-без LLM:

```bash
export LLM_PROVIDER=fallback
```

Для GitHub Pull Request:

```bash
export GITHUB_TOKEN=...
```

Не сохраняйте токены, `.env`, ключи и credentials в проекте или prompt.

## Запуск MCP-сервера

Локально:

```bash
python server/mcp_server.py
```

MCP endpoint по умолчанию:

```text
http://localhost:8000/sse
```

## Запуск harness

С ручным подтверждением:

```bash
python -m orchestrator.graph "описание задачи"
```

С автоматическим approval:

```bash
python -m orchestrator.graph "описание задачи" --yes
```

Автоматический approval следует использовать только в учебных сценариях
или после настройки тестов проекта.

Запуск demo:

```bash
./demo.sh
```

### Подтверждение через HTTP Approval UI

Граф без `--yes` останавливается на review и печатает `thread_id`.
Запусти approval-сервер в отдельном терминале:

```bash
uvicorn orchestrator.approval:app --host 0.0.0.0 --port 8001
```

Посмотреть pending-diff:

```bash
curl http://localhost:8001/approvals/<thread_id>
```

Подтвердить или отклонить:

```bash
curl -X POST http://localhost:8001/approvals/<thread_id> \
  -H "Content-Type: application/json" \
  -d '{"decision": "approve"}'
```

Значение `decision`: `approve` или `reject`.

## Примеры задач

Исправить падающий тест:

```bash
python -m orchestrator.graph "Исправь падающий тест TestName" --yes
```

Исправить конкретный модуль:

```bash
python -m orchestrator.graph "Исправь обработку параметров в TConfigLoader.py"
```

Анализ Python-проекта:

```bash
python -m orchestrator.graph "Добавь pytest-тесты для utilites.py"
```

Проверить Docker-конфигурацию:

```bash
python -m orchestrator.graph "Проверь Docker-конфигурацию и предложи исправление"
```

## Настройка реального проекта

По умолчанию harness ищет вложенный Git-репозиторий в `workspace/`.
Для явной настройки задайте корень проекта:

```bash
export PROJECT_ROOT="$PWD/workspace/Dictophone-Prepare"
```

Для проекта Dictophone-Prepare:

- Source-код: `docker/src/`
- Зависимости: `docker/requirements.txt`
- Dockerfile: `docker/Dockerfile`
- Compose: `docker/docker-compose.yml`
- Точка входа: `docker/src/DictPrepare.py`

Если pytest-тесты отсутствуют, tester выполняет compile-проверку
через `python -m compileall`.

## Запуск Ollama

Поднять Ollama в Docker Compose:

```bash
docker compose up -d ollama
```

Скачать модель:

```bash
docker compose exec ollama ollama pull qwen2.5-coder:1.5b
```

Проверить Ollama:

```bash
curl http://localhost:11434/api/tags
```

## Docker sandbox

Собрать Python-sandbox:

```bash
docker build -t harness-sandbox:latest ./sandbox
```

Собрать Java-sandbox:

```bash
docker build -t harness-java-sandbox:latest \
  -f sandbox/java.Dockerfile sandbox/
```

Поднять сервисы Compose:

```bash
docker compose up -d
docker compose ps
docker compose logs -f
```

## Evals

Запустить полный набор:

```bash
pytest evals/ -v
```

Запустить отдельный набор:

```bash
pytest evals/test_config.py -v
pytest evals/test_worktree.py -v
pytest evals/test_stage2_3.py -v
pytest evals/test_real_project.py -v
```

## Git и worktree

Показать активные worktree:

```bash
git -C workspace worktree list
```

Показать изменения основного workspace:

```bash
git -C workspace/Dictophone-Prepare status --short
git -C workspace/Dictophone-Prepare diff
```

Очистить устаревшие worktree:

```bash
git -C workspace worktree prune
```

Список веток проекта:

```bash
git -C workspace/Dictophone-Prepare branch --show-current
git -C workspace/Dictophone-Prepare branch -a
```

## Метрики и traces

Посмотреть последние run-метрики:

```bash
tail -n 20 state/metrics.jsonl
```

Посмотреть последние MCP tool calls:

```bash
tail -n 20 traces/tool_calls.jsonl
```

Посмотреть SQLite-состояние harness:

```bash
ls -l state/harness.db*
```

## GitHub Pull Request

GitHub-интеграция создаёт ветку, commit, push и PR через `gh`.
Перед запуском:

```bash
export GITHUB_TOKEN=...
gh auth status
```

Автоматический merge harness не выполняет.

## Рекомендуемый рабочий процесс

1. Задайте `PROJECT_ROOT`.
2. Добавьте или проверьте pytest-тесты.
3. Запустите MCP-сервер.
4. Запустите harness с конкретной objective.
5. Проверьте предложенный diff и structured findings.
6. Подтвердите изменение вручную.
7. Проверьте sandbox-результат.
8. Оставьте successful diff в workspace или опубликуйте ветку/PR.

## Ограничения

- Harness не применяет неодобренный diff.
- Finalizer не переносит failing diff.
- Diff, изменённый после review, отклоняется по хешу.
- Тесты должны быть воспроизводимыми и не требовать внешних network-сервисов.
- Для Dictophone-Prepare требуется добавить unit-тесты для полноценного
  автоматического исправления и проверки регрессий.
