# Coursework Agent (FastAPI + LangGraph + WebSocket)

Сервис для генерации курсовых работ с live-трассировкой выполнения графа в веб-интерфейсе.

## Возможности

- Генерация курсовой через `LangGraph`.
- WebSocket-канал с событиями выполнения (`node.started`, `trace.state_diff`, `quality.updated`, `run.completed`).
- Ограничение `single_active_run` (один активный run на сессию).
- Экспорт результата в `.docx`.
- Управление целевым объемом документа (20-50 страниц).

## Структура

- `coursework_agent/app.py` - FastAPI app, HTTP и WebSocket endpoints.
- `coursework_agent/graph/` - state + сборка графа.
- `coursework_agent/nodes/` - ноды пайплайна.
- `coursework_agent/services/` - LLM клиент, quality evaluator, docx exporter и т.д.
- `static/index.html` - single-page UI для запуска и мониторинга run.

## Быстрый старт

1. Создай виртуальное окружение и установи зависимости:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

2. Создай `.env` из примера:

```bash
cp .env-example .env
```

3. Заполни обязательные переменные в `.env`:

- `YANDEX_OAUTH_TOKEN`
- `YANDEX_FOLDER_ID`
- `API_MODEL_API`
- `API_MODEL_URI`

4. Запусти сервер:

```bash
python run_server.py
```

5. Открой UI:

- [http://127.0.0.1:8000](http://127.0.0.1:8000)

## API

### HTTP

- `POST /coursework/generate` - запуск генерации через HTTP.
- `POST /chat/message` - простой chat endpoint.

### WebSocket

- `WS /ws/coursework/{session_id}` - управление run и получение trace.

#### Клиент -> сервер

- `run.start`
- `run.cancel`
- `chat.ask`

#### Сервер -> клиент

- `run.accepted`, `run.rejected_active`
- `node.started`, `node.finished`, `node.error`
- `trace.state_diff`, `trace.retry`, `trace.fallback`, `trace.recursion_block`, `trace.volume_progress`
- `quality.updated`
- `run.completed`, `run.failed`, `run.cancelled`

## Тесты

```bash
.venv/bin/python -m pytest coursework_agent/tests -q
```

