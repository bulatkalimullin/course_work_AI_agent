"""Локальный запуск coursework_agent FastAPI через uvicorn."""

import uvicorn


if __name__ == "__main__":
    uvicorn.run("coursework_agent.app:app", host="127.0.0.1", port=8000, reload=True)
