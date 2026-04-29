# Coursework Agent

FastAPI + LangGraph сервис генерации курсовых работ с WebSocket-трассировкой, экспортом в DOCX и проверкой форматирования по ГОСТ.

## Архитектура

- `app` — FastAPI backend + WebSocket.
- `postgres+pgvector` — векторное хранилище (инфраструктурно готово).
- `redis` — state backend для запуска и координации.

## Быстрый старт (локально, без Docker)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env-example .env
python run_server.py
```

UI: [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Запуск через Docker

1. Подготовь `.env`:

```bash
cp .env-example .env
```

2. Подними стек:

```bash
docker compose up --build
```

Сервисы:
- `app` — порт `8000`
- `postgres` — порт `5432`
- `redis` — порт `6379`

## Упаковка (exe/deb/AppImage/macOS)

Используется `PyInstaller` + platform scripts:

- `scripts/build_exe.sh`
- `scripts/build_deb.sh`
- `scripts/build_appimage.sh`
- `scripts/build_macos.sh`
- `scripts/build_all.sh`

## Документация

- `docs/ENV_SETUP.md` — подробный разбор `.env` и откуда брать значения.
- `docs/DEPLOYMENT.md` — Docker/инфраструктура, healthchecks, pgvector.
- `docs/PACKAGING.md` — сборка `exe/deb/AppImage/macOS`.

## API

### HTTP
- `POST /coursework/generate`
- `POST /chat/message`

### WebSocket
- `WS /ws/coursework/{session_id}`

Client -> server:
- `run.start`
- `run.cancel`
- `chat.ask`

Server -> client:
- `run.accepted`, `run.rejected_active`
- `node.started`, `node.finished`, `node.error`
- `trace.state_diff`, `trace.retry`, `trace.fallback`, `trace.recursion_block`, `trace.volume_progress`
- `quality.updated`
- `run.completed`, `run.failed`, `run.cancelled`

## Тесты

```bash
.venv/bin/python -m pytest coursework_agent/tests -q
```

