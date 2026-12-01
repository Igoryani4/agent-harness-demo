### 1. Сборка (Docker-образы для sandbox)

```bash
docker build -t harness-sandbox:latest ./sandbox && \
docker build -t harness-java-sandbox:latest -f sandbox/java.Dockerfile sandbox/
```

### 2. Запуск MCP-сервера

```bash
python server/mcp_server.py
```

### 3. Запуск Inspector

```bash
npx @modelcontextprotocol/inspector
```

---

**Подключение в Inspector:** Transport = `SSE`, URL = `http://localhost:8000/sse` → **Connect**.

**Ollama (если нужна LLM):** `docker compose up -d ollama` — отдельно, один раз.

Понял — «так же для контейнера». Вот три команды для контейнерного запуска.

---

### 1. Сборка (все образы разом)

```bash
docker compose build
```

Или по отдельности:
```bash
docker build -t harness-sandbox:latest ./sandbox
docker build -t harness-java-sandbox:latest -f sandbox/java.Dockerfile sandbox/
```

---

### 2. Запуск MCP-сервера в контейнере

```bash
docker compose up -d mcp-server
```

Проверка, что поднялся:
```bash
docker compose ps mcp-server
docker compose logs -f mcp-server
```

---

### 3. Запуск Inspector в контейнере

У Inspector нет официального compose-сервиса — он запускается как отдельный контейнер и подключается к MCP-серверу **по имени сервиса** внутри compose-сети:

```bash
docker run --rm -it --network agent-harness-demo_harness \
  -p 6274:6274 -p 6277:6277 \
  -e HOST=0.0.0.0 \
  ghcr.io/modelcontextprotocol/inspector:latest
```

Затем открой `http://localhost:6274` → Transport = **SSE** → URL = `http://mcp-server:8000/sse` (имя сервиса, не `localhost`).

---

### Бонус: Ollama в контейнере

```bash
docker compose up -d ollama
docker compose exec ollama ollama pull qwen2.5-coder:7b
```

---

### Всё разом

```bash
docker compose up -d ollama mcp-server
docker compose exec ollama ollama pull qwen2.5-coder:7b
```

Пришли вывод `docker compose ps` — проверим, что все сервисы healthy.