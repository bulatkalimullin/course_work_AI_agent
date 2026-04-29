# Deployment Guide

## Docker stack

Состав:
- `app` (`coursework_agent`)
- `postgres` (`pgvector/pgvector:pg16`)
- `redis` (`redis:7-alpine`)

## Шаги запуска

1. Подготовить окружение:

```bash
cp .env-example .env
```

2. Поднять сервисы:

```bash
docker compose up --build
```

3. Проверить доступность:
- app: `http://127.0.0.1:8000`
- postgres: `localhost:5432`
- redis: `localhost:6379`

## Healthchecks

- `app`: HTTP health through `/`.
- `postgres`: `pg_isready`.
- `redis`: `redis-cli ping`.

## pgvector init

При первом старте Postgres выполняется:

`docker/postgres/init/01_pgvector.sql`

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

## Логи

```bash
docker compose logs -f app
docker compose logs -f postgres
docker compose logs -f redis
```

## Остановка

```bash
docker compose down
```

Удалить тома (осторожно, удаляет данные):

```bash
docker compose down -v
```
