# How It Works

Этот документ описывает, как система работает end-to-end: от UI до DOCX.

## 1. Компоненты

- **Frontend**: `static/index.html`
  - SPA-интерфейс с WebSocket.
  - Запускает run (`run.start`) и получает live trace.
- **Backend API**: `coursework_agent/app.py`
  - FastAPI + WebSocket gateway.
  - Координирует запуск графа, отправляет события клиенту.
- **LangGraph pipeline**: `coursework_agent/graph/builder.py` + `coursework_agent/nodes/*`
  - Последовательность нод генерации, проверки качества и экспорта.
- **DOCX services**: `coursework_agent/services/docx_exporter.py`
  - Экспорт в DOCX.
  - Аудит по ГОСТ и hard-autofix форматирования.
- **Infra (optional)**: Docker stack
  - `postgres+pgvector` для векторного слоя.
  - `redis` для state backend.

## 2. Жизненный цикл run

1. UI отправляет `run.start` в `WS /ws/coursework/{session_id}`.
2. Backend валидирует payload и policy `single_active_run`.
3. `run_coursework()` запускает LangGraph с начальным `state`.
4. Каждая нода:
   - получает `state`,
   - обновляет его,
   - emits trace-события (`node.started`, `trace.state_diff`, `node.finished`).
5. После `docx_export` выполняются:
   - `docx_quality_audit_node` (метрики до исправления),
   - `docx_format_fix_node` (hard-autofix),
   - `final_report_node` (финальная сводка).
6. Backend отправляет `run.completed` с:
   - путём к файлу,
   - оценкой страниц,
   - отчетом по качеству и DOCX-аудиту.

## 3. Что приходит в WebSocket

- Статус run:
  - `run.accepted`, `run.rejected_active`, `run.completed`, `run.failed`, `run.cancelled`.
- События графа:
  - `node.started`, `node.finished`, `node.error`.
- Трассировка:
  - `trace.state_diff`, `trace.retry`, `trace.fallback`, `trace.recursion_block`, `trace.volume_progress`.
- Метрики:
  - `quality.updated`.

## 4. DOCX качество (ГОСТ)

Проверяется:
- поля страницы,
- шрифт/кегль,
- межстрочный интервал,
- абзацный отступ,
- выравнивание,
- цвет текста (включая theme color).

Hard-autofix:
- приводит стили и run-ы к ГОСТ,
- выставляет черный цвет текста,
- сбрасывает theme color,
- повторно прогоняет аудит.

## 5. Что нужно в `.env`

Смотри:
- `docs/ENV_SETUP.md` — подробный разбор всех переменных.
- `.env-example` — рабочий шаблон.

Минимально для модели:
- `YANDEX_OAUTH_TOKEN`
- `YANDEX_FOLDER_ID`
- `API_MODEL_API`
- `API_MODEL_URI`

Для инфраструктуры:
- Postgres (`DATABASE_URL`, ...)
- Redis (`REDIS_URL` или `REDIS_HOST/REDIS_PORT`)

## 6. Режимы запуска

- **Локально без Docker**: `python run_server.py`
- **Docker compose**: `docker compose up --build`
- **Пакеты**: scripts в `scripts/` и описание в `docs/PACKAGING.md`
