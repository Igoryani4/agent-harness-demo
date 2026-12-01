# Статус реализации coding harness

## Реализованные этапы

### Этап 1. Надёжная основа

- MCP-клиент читает `MCP_URL` из окружения.
- SQLite-конфигурация читает `SQLITE_PATH` из окружения.
- `demo.sh` не удаляет изменения workspace и прекращает работу при dirty-state.
- Eval fixture сохраняет и восстанавливает локальные изменения через git stash.
- Для каждой задачи создаётся отдельный Git worktree.
- После reject, ошибки тестов или применения worktree удаляется.
- Изменения переносятся в основной workspace только после успешных тестов.

### Этап 2. Качество кода

- Coder получает контекст из Java, Python, Kotlin, JavaScript, XML, YAML и Markdown-файлов.
- В контекст передаются `AGENTS.md` и Maven-конфигурация.
- Добавлен отдельный агент-исследователь для поиска релевантных файлов.
- Reviewer возвращает решение, комментарий и структурированные замечания.
- Review findings имеют уровни критичности: CRITICAL, HIGH.
- Diff получает SHA-256-хеш для проверки неизменности.

### Этап 3. Безопасное применение

- Проверяются допустимые пути внутри worktree.
- Запрещается изменение тестовых файлов.
- Повторно проверяется хеш diff перед применением.
- Patch применяется только после одобрения reviewer/human gate.
- Результат тестов и длительность сохраняются в состоянии.

### Этап 4. Многоагентность

Текущая цепочка обработки:

```text
planner -> researcher -> coder -> reviewer -> applier -> tester -> finalizer
```

- Planner формирует план и создаёт worktree.
- Researcher собирает релевантный контекст.
- Coder предлагает diff.
- Reviewer проверяет diff.
- Applier применяет diff в worktree.
- Tester запускает изолированные проверки.
- Finalizer переносит успешный diff в основной workspace.
- Cleanup удаляет временный worktree при остановке или ошибке.

## Контракты ролей

| Роль | Разрешённые действия | Запрещённые действия |
|---|---|---|
| Planner | Создать план и worktree | Изменять файлы |
| Researcher | Читать и индексировать контекст | Предлагать patch или запускать команды |
| Coder | Предложить unified diff | Применять diff напрямую |
| Reviewer | Вернуть решение и findings | Изменять diff |
| Applier | Применить одобренный diff в worktree | Менять workspace без финализации |
| Tester | Запустить sandbox-тесты | Изменять исходные файлы |
| Finalizer | Перенести прошедший тестовый diff | Переносить reject или failing diff |

Review findings должны иметь критичность `CRITICAL`, `HIGH`, `MEDIUM` или `LOW`.

### Этап 5. Интеграция

- Добавлен GitHub Actions workflow `.github/workflows/harness.yml`.
- Workflow запускает тесты и eval-сценарии для push и pull request.
- Run-метрики сохраняются в `state/metrics.jsonl`.
- Добавлен опциональный GitHub PR-процесс через `GITHUB_TOKEN` и `gh`.
- CI сохраняет трассы и метрики как артефакты.

### Этап 6. HTTP Approval UI

- Добавлен approval-сервер `orchestrator/approval.py` (Starlette + uvicorn).
- `GET /approvals/{thread_id}` возвращает pending-diff и комментарий reviewer.
- `POST /approvals/{thread_id}` с `{"decision": "approve"|"reject"}` возобновляет граф.
- `run()` без `--yes` останавливается на review и печатает `thread_id` + команды curl.
- Метрики для HTTP-approval записываются в момент возобновления.

## Ключевые файлы

- `orchestrator/worktree.py` — создание и удаление worktrees.
- `orchestrator/nodes/researcher.py` — сбор контекста проекта.
- `orchestrator/nodes/coder.py` — подготовка patch-контекста.
- `orchestrator/nodes/reviewer.py` — review и findings.
- `orchestrator/nodes/applier.py` — безопасное применение diff.
- `orchestrator/nodes/tester.py` — изолированный запуск тестов.
- `orchestrator/nodes/finalizer.py` — перенос успешного diff.
- `orchestrator/nodes/cleanup.py` — очистка worktree.
- `orchestrator/graph.py` — orchestration-граф.
- `orchestrator/approval.py` — HTTP Approval UI (approve/reject).
- `evals/` — конфигурационные, worktree, safety и harness-тесты.

## Проверки

Адаптирован реальный проект `Dictophone-Prepare`:

- Определён как Python/Docker-проект.
- Source-корень: `docker/src`.
- Сборка описана Dockerfile и `docker/requirements.txt`.
- Добавлен pytest-oracle: `docker/src/tests/` (utilites и загрузка конфигурации).
- При отсутствии тестов harness выполняет `compileall` исходников.

Полный набор evals завершается успешно:

```text
17 passed
```

Дополнительно проверены:

- синтаксис Python-модулей через `compileall`;
- отсутствие whitespace-ошибок в diff;
- отсутствие временных worktree после прогона.
