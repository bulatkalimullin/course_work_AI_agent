# ENV Setup Guide

Этот документ объясняет, что прокидывать в `.env`, зачем нужны переменные и где взять значения.

## 1) Минимальный набор для запуска

Обязательно:

- `YANDEX_OAUTH_TOKEN`
- `YANDEX_FOLDER_ID`
- `API_MODEL_API`
- `API_MODEL_URI`

Инфраструктура (рекомендуется для Docker):

- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
- `DATABASE_URL`
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_URL`
- `STATE_BACKEND=redis`

## 2) Где брать значения (Yandex Cloud)

### `YANDEX_OAUTH_TOKEN`
- Получается из аккаунта Yandex Cloud / IAM через OAuth flow.
- Хранить как секрет, не коммитить.

### `YANDEX_FOLDER_ID`
- В Yandex Cloud Console в карточке нужного Folder.

### `API_MODEL_URI`
Формат:
`gpt://<folder_id>/<model_name>/<version>`

Пример:
`gpt://b1xxxxxxxxxxxxx/yandexgpt-lite/latest`

### `API_MODEL_API`
Обычно:
`https://llm.api.cloud.yandex.net/foundationModels/v1`

## 3) Postgres + pgvector

### `DATABASE_URL`
Формат:
`postgresql://<user>:<password>@<host>:<port>/<db>`

Docker пример:
`postgresql://coursework:coursework@postgres:5432/coursework`

## 4) Redis

### `REDIS_URL`
Формат:
`redis://<host>:<port>/<db_index>`

Docker пример:
`redis://redis:6379/0`

## 5) Режимы state backend

- `STATE_BACKEND=memory` — без Redis, только локальная память процесса.
- `STATE_BACKEND=redis` — с Redis, нужно задать `REDIS_URL` или `REDIS_HOST`.

## 6) Пример .env для Docker

```env
APP_BASE_URL=http://localhost:8000
LOG_LEVEL=INFO
STATE_BACKEND=redis

YANDEX_OAUTH_TOKEN=your_oauth_token_here
YANDEX_FOLDER_ID=your_folder_id_here
API_MODEL_API=https://llm.api.cloud.yandex.net/foundationModels/v1
API_MODEL_URI=gpt://your_folder_id/yandexgpt-lite/latest
FALLBACK_MODEL_URI=gpt://your_folder_id/yandexgpt/latest
YANDEX_IAM_TOKEN_URL=https://iam.api.cloud.yandex.net/iam/v1/tokens

POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=coursework
POSTGRES_USER=coursework
POSTGRES_PASSWORD=coursework
DATABASE_URL=postgresql://coursework:coursework@postgres:5432/coursework

REDIS_HOST=redis
REDIS_PORT=6379
REDIS_URL=redis://redis:6379/0
```
