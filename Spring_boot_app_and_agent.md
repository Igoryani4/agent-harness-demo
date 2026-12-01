Отлично. Раз мы уже прошли путь от MCP-сервера до оркестратора на Python, самое время посмотреть, как те же идеи (агент + инструменты + контроллер) выглядят в мире Java. Это не переписывание harness'а, а **другой класс приложения**: не «инструмент для разработки», а «сервис, внутри которого живёт агент».

Ниже — минимальный, но рабочий скелет на **Spring Boot 3.5.x + Spring AI 1.1.x**, который можно взять и сразу запустить. В конце — куда двигаться, если понадобится production-уровень.

---

### 🏗️ Архитектура: что мы строим

Самый простой и распространённый паттерн для старта — это **ChatClient + @Tool + REST-контроллер**.

- **Контроллер** принимает запрос пользователя.
- **Сервис** оборачивает `ChatClient` и регистрирует в нём инструменты (`@Tool`).
- **LLM** сама решает, какой инструмент вызвать, на основе описания метода.
- **Инструменты** — это обычные Spring-бины с методами, помеченными `@Tool`.

Для локальной разработки (как у тебя сейчас с Ollama) подойдёт стартер `spring-ai-starter-model-ollama`. Для продакшена — OpenAI, Anthropic или внутренний шлюз.

---

### 📦 Шаг 1: `pom.xml`

Создай проект на [start.spring.io](https://start.spring.io) (Spring Web, Java 17, Spring Boot 3.5.x) или добавь зависимости вручную.

```xml
<project>
    <!-- ... -->
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.5.6</version> <!-- или актуальная 3.5.x -->
    </parent>

    <properties>
        <java.version>17</java.version>
        <spring-ai.version>1.1.0</spring-ai.version> <!-- проверь последнюю версию -->
    </properties>

    <dependencyManagement>
        <dependencies>
            <dependency>
                <groupId>org.springframework.ai</groupId>
                <artifactId>spring-ai-bom</artifactId>
                <version>${spring-ai.version}</version>
                <type>pom</type>
                <scope>import</scope>
            </dependency>
        </dependencies>
    </dependencyManagement>

    <dependencies>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-web</artifactId>
        </dependency>

        <!-- Для локальной Ollama -->
        <dependency>
            <groupId>org.springframework.ai</groupId>
            <artifactId>spring-ai-starter-model-ollama</artifactId>
        </dependency>

        <!-- Или для OpenAI: -->
        <!-- <dependency>
            <groupId>org.springframework.ai</groupId>
            <artifactId>spring-ai-starter-model-openai</artifactId>
        </dependency> -->
    </dependencies>
</project>
```

---

### ⚙️ Шаг 2: `application.properties`

```properties
spring.application.name=spring-ai-agent-demo
server.port=8080

# --- Вариант с Ollama (локально) ---
spring.ai.ollama.base-url=http://localhost:11434
spring.ai.ollama.chat.options.model=qwen2.5-coder:7b

# --- Вариант с OpenAI ---
# spring.ai.openai.api-key=${OPENAI_API_KEY}
# spring.ai.openai.chat.options.model=gpt-4o-mini
```

---

### 🛠️ Шаг 3: Инструмент (`@Tool`)

Этот класс — аналог твоего MCP-tool `read_file`, но на Java. Обрати внимание на `description` — именно по нему LLM решает, когда вызывать метод.

```java
package com.example.agentdemo.tools;

import org.springframework.ai.tool.annotation.Tool;
import org.springframework.stereotype.Component;

@Component
public class ProjectTools {

    @Tool(description = "Возвращает текущее время в указанной таймзоне (IANA ID)")
    public String getCurrentTime(String timeZone) {
        return java.time.ZonedDateTime.now(java.time.ZoneId.of(timeZone))
                .format(java.time.format.DateTimeFormatter.ISO_ZONED_DATE_TIME);
    }

    @Tool(description = "Ищет текст в файлах проекта и возвращает совпадения")
    public String searchCodebase(String pattern) {
        // Здесь мог бы быть вызов твоего MCP-сервера или git grep
        return "Найдено 0 совпадений для: " + pattern;
    }
}
```

---

### 🧠 Шаг 4: Сервис с `ChatClient`

Здесь собирается «мозг» агента. В `ChatClient` регистрируются инструменты и системная инструкция.

```java
package com.example.agentdemo.service;

import com.example.agentdemo.tools.ProjectTools;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.stereotype.Service;

@Service
public class AgentService {

    private final ChatClient chatClient;

    public AgentService(ChatClient.Builder builder, ProjectTools tools) {
        this.chatClient = builder
                .defaultSystem("""
                        Ты — полезный ассистент-разработчик.
                        У тебя есть инструменты. Используй их, когда это уместно.
                        Отвечай кратко и по делу.
                        """)
                .defaultTools(tools) // регистрируем бины с @Tool
                .build();
    }

    public String chat(String userMessage) {
        return chatClient.prompt()
                .user(userMessage)
                .call()
                .content();
    }
}
```

---

### 🌐 Шаг 5: REST-контроллер

```java
package com.example.agentdemo.controller;

import com.example.agentdemo.service.AgentService;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/agent")
public class AgentController {

    private final AgentService agentService;

    public AgentController(AgentService agentService) {
        this.agentService = agentService;
    }

    record ChatRequest(String message) {}
    record ChatResponse(String reply) {}

    @PostMapping
    public ChatResponse chat(@RequestBody ChatRequest request) {
        String reply = agentService.chat(request.message());
        return new ChatResponse(reply);
    }
}
```

---

### ✅ Шаг 6: Запуск и проверка

```bash
mvn spring-boot:run
```

В другом терминале:

```bash
curl -X POST http://localhost:8080/api/agent \
  -H "Content-Type: application/json" \
  -d '{"message": "Который сейчас час в Москве?"}'
```

Ожидаемый сценарий: LLM видит инструмент `getCurrentTime`, решает его вызвать, получает результат и формулирует ответ. Это **точно та же логика** `ChatClient → LLM планирует tool → @Tool`, что и в Python-harness, только без ручного оркестратора.

---

### 🚀 Куда двигаться дальше (production-уровень)

Когда захочется не просто «ответить на вопрос», а сделать полноценного агента с памятью, оркестрацией и sandbox'ом:

1.  **HarnessAgent (AgentScope Java)**. Если нужен «HarnessAgent из коробки» — с workspace, долгой памятью, сессиями, sub-agent'ами и sandbox'ом — это фреймворк, который позиционируется как production-решение для Java-агентов, глубоко интегрированное со Spring Boot. Он даёт готовый runtime поверх Spring AI.

2.  **LangGraph4j**. Если нужна графовая оркестрация, как в нашем Python-демо (`StateGraph`, `conditional_edges`, `interrupt` для human-in-the-loop), есть `langgraph4j-springai-agentexecutor`. Он даёт `AgentExecutor` (ReAct-петля) и `AgentExecutorEx` с **approval gates** — прямым аналогом нашего `interrupt()`.

3.  **Связка с текущим harness**. Твой MCP-сервер можно переиспользовать: Spring AI умеет подключать MCP-tools, а `@Tool`-методы могут быть thin-обёртками над вызовами твоего Python-сервера. Тогда «мозг» будет на Java, а «руки» (read_file, git_diff, run_tests) — на уже проверенном MCP.

---

Если хочешь, следующим шагом могу:
- **A.** Развернуть `AgentService` с `ChatClient`, который ходит в **Ollama** и использует `searchCodebase` как `@Tool` (полный рабочий пример под твой стек).
- **B.** Показать, как подключить **LangGraph4j** для approval-gate (Java-аналог `interrupt()`).
- **C.** Набросать **HarnessAgent**-конфигурацию (если хочешь сразу production-каркас).

Что из этого ближе?