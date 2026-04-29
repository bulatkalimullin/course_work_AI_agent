"""Мини FAQ-бот с RAG на FastAPI + LangChain."""

import math
import os
from io import BytesIO
from typing import Any

import httpx
from dotenv import load_dotenv
from docx import Document
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from pydantic import BaseModel, Field

load_dotenv()

app = FastAPI(title="FAQ RAG Bot")


class IndexRequest(BaseModel):
    """Запрос для индексации базы знаний."""

    text: str = Field(min_length=1)


class IndexResponse(BaseModel):
    """Ответ после индексации текста."""

    chunks_indexed: int


class AskRequest(BaseModel):
    """Запрос на вопрос к базе знаний."""

    question: str = Field(min_length=1)


class AskResponse(BaseModel):
    """Ответ FAQ-бота."""

    answer: str
    top_chunks: list[str]


class ChunkRecord(BaseModel):
    """Один фрагмент знаний и его embedding."""

    text: str
    embedding: list[float]


knowledge_base: list[ChunkRecord] = []
SUPPORTED_FILE_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}
MAX_FILES_PER_QUESTION = 5
MAX_FILE_SIZE_BYTES = 2 * 1024 * 1024


def _first_non_empty(*values: str | None) -> str | None:
    for value in values:
        if value and value.strip():
            return value.strip()
    return None


def _normalize_completion_url(base_url: str) -> str:
    if base_url.endswith("/completion"):
        return base_url
    return f"{base_url.rstrip('/')}/completion"


def _normalize_embeddings_url(base_url: str) -> str:
    if base_url.endswith("/textEmbedding"):
        return base_url
    return f"{base_url.rstrip('/')}/textEmbedding"


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    numerator = sum(x * y for x, y in zip(left, right))
    left_norm = math.sqrt(sum(x * x for x in left))
    right_norm = math.sqrt(sum(y * y for y in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return numerator / (left_norm * right_norm)


def _build_config() -> dict[str, str]:
    oauth_token = _first_non_empty(
        os.getenv("YANDEX_OAUTH_TOKEN"),
        os.getenv("PASSPORT_TOKEN"),
    )
    folder_id = _first_non_empty(
        os.getenv("YANDEX_FOLDER_ID"),
        os.getenv("INDETIFIER_FOLDER"),
        os.getenv("IDENTIFIER_FOLDER"),
    )
    base_api_url = _first_non_empty(
        os.getenv("YANDEX_IMAGE_API_URL"),
        os.getenv("API_MODEL_API"),
    )
    completion_model_uri = _first_non_empty(
        os.getenv("API_MODEL_URI"),
        os.getenv("YANDEX_MODEL_URI"),
    )
    embeddings_model_uri = _first_non_empty(
        os.getenv("EMBEDDINGS_MODEL"),
        os.getenv("EMBEDDING_MODEL"),
    )
    iam_token_url = _first_non_empty(
        os.getenv("YANDEX_IAM_TOKEN_URL"),
        os.getenv("API_IAM_TOKEN"),
        "https://iam.api.cloud.yandex.net/iam/v1/tokens",
    )

    missing: list[str] = []
    if not oauth_token:
        missing.append("YANDEX_OAUTH_TOKEN/PASSPORT_TOKEN")
    if not folder_id:
        missing.append("YANDEX_FOLDER_ID/INDETIFIER_FOLDER")
    if not base_api_url:
        missing.append("API_MODEL_API")
    if not completion_model_uri:
        missing.append("API_MODEL_URI/YANDEX_MODEL_URI")
    if not embeddings_model_uri:
        missing.append("EMBEDDINGS_MODEL")
    if not iam_token_url:
        missing.append("YANDEX_IAM_TOKEN_URL/API_IAM_TOKEN")
    if missing:
        raise RuntimeError(f"Set env vars: {', '.join(missing)}")

    return {
        "oauth_token": oauth_token,
        "folder_id": folder_id,
        "completion_url": _normalize_completion_url(base_api_url),
        "embeddings_url": _normalize_embeddings_url(base_api_url),
        "completion_model_uri": completion_model_uri,
        "embeddings_model_uri": embeddings_model_uri,
        "iam_token_url": iam_token_url,
    }


async def _fetch_iam_token(*, oauth_token: str, iam_token_url: str) -> str:
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            iam_token_url,
            json={"yandexPassportOauthToken": oauth_token},
        )
    response.raise_for_status()
    payload = response.json()
    token = payload.get("iamToken")
    if not token:
        raise RuntimeError("IAM response has no iamToken")
    return token


async def _get_embedding(
    *,
    text: str,
    embeddings_url: str,
    model_uri: str,
    iam_token: str,
    folder_id: str,
) -> list[float]:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            embeddings_url,
            headers={
                "Authorization": f"Bearer {iam_token}",
                "x-folder-id": folder_id,
                "Content-Type": "application/json",
            },
            json={
                "modelUri": model_uri,
                "text": text,
            },
        )
    response.raise_for_status()
    payload = response.json()
    embedding = payload.get("embedding")
    if not isinstance(embedding, list):
        raise RuntimeError("Embedding response has no 'embedding' list")
    return [float(value) for value in embedding]


async def _ask_llm(
    *,
    completion_url: str,
    iam_token: str,
    folder_id: str,
    model_uri: str,
    user_prompt: str,
) -> str:
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Ты FAQ-бот и отвечаешь только на основе переданного контекста. "
                "Если ответа в контексте нет, так и напиши.",
            ),
            ("human", "{input_text}"),
        ]
    )
    messages = prompt.format_messages(input_text=user_prompt)
    role_map = {
        "human": "user",
        "ai": "assistant",
        "system": "system",
    }
    payload: dict[str, Any] = {
        "modelUri": model_uri,
        "completionOptions": {
            "stream": False,
            "temperature": 0.1,
            "maxTokens": "600",
        },
        "messages": [
            {"role": role_map.get(msg.type, msg.type), "text": msg.content}
            for msg in messages
        ],
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            completion_url,
            headers={
                "Authorization": f"Bearer {iam_token}",
                "x-folder-id": folder_id,
                "Content-Type": "application/json",
            },
            json=payload,
        )
    response.raise_for_status()
    body = response.json()
    return (
        body.get("result", {})
        .get("alternatives", [{}])[0]
        .get("message", {})
        .get("text", "")
        .strip()
    )


def _split_text_to_chunks(text: str, chunk_size: int = 300) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=40,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return [
        chunk.strip()
        for chunk in splitter.split_text(text)
        if chunk.strip() and len(chunk.strip()) >= 30
    ]


def _extract_text_from_file(filename: str, content: bytes) -> str:
    extension = os.path.splitext(filename)[1].lower()
    if extension not in SUPPORTED_FILE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type for '{filename}'. "
                "Allowed: .txt, .md, .pdf, .docx"
            ),
        )

    if extension in {".txt", ".md"}:
        return content.decode("utf-8", errors="ignore")

    if extension == ".pdf":
        reader = PdfReader(BytesIO(content))
        return "\n".join((page.extract_text() or "") for page in reader.pages)

    if extension == ".docx":
        document = Document(BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    return ""


@app.get("/")
async def root() -> FileResponse:
    """Отдать клиентскую страницу."""
    return FileResponse("static/index.html")


@app.post("/index", response_model=IndexResponse)
async def index_text(payload: IndexRequest) -> IndexResponse:
    """Проиндексировать текст базы знаний в in-memory хранилище."""
    try:
        config = _build_config()
        iam_token = await _fetch_iam_token(
            oauth_token=config["oauth_token"],
            iam_token_url=config["iam_token_url"],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Config/auth error: {exc}") from exc

    chunks = _split_text_to_chunks(payload.text, chunk_size=300)
    if not chunks:
        raise HTTPException(status_code=400, detail="Text is empty after chunking.")

    new_records: list[ChunkRecord] = []
    for chunk in chunks:
        try:
            embedding = await _get_embedding(
                text=chunk,
                embeddings_url=config["embeddings_url"],
                model_uri=config["embeddings_model_uri"],
                iam_token=iam_token,
                folder_id=config["folder_id"],
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Embedding error: {exc}") from exc
        new_records.append(ChunkRecord(text=chunk, embedding=embedding))

    knowledge_base.clear()
    knowledge_base.extend(new_records)
    return IndexResponse(chunks_indexed=len(knowledge_base))


@app.post("/ask", response_model=AskResponse)
async def ask(
    question: str = Form(..., min_length=1),
    files: list[UploadFile] | None = File(default=None),
) -> AskResponse:
    """Ответить на вопрос по top-3 релевантным чанкам."""
    if not knowledge_base:
        raise HTTPException(status_code=400, detail="Knowledge base is empty. Call /index first.")

    uploaded_files = files or []
    if len(uploaded_files) > MAX_FILES_PER_QUESTION:
        raise HTTPException(
            status_code=400,
            detail=f"Too many files. Max {MAX_FILES_PER_QUESTION} files per question.",
        )

    try:
        config = _build_config()
        iam_token = await _fetch_iam_token(
            oauth_token=config["oauth_token"],
            iam_token_url=config["iam_token_url"],
        )
        question_embedding = await _get_embedding(
            text=question,
            embeddings_url=config["embeddings_url"],
            model_uri=config["embeddings_model_uri"],
            iam_token=iam_token,
            folder_id=config["folder_id"],
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Question embedding/auth error: {exc}") from exc

    scored_base = [
        (record.text, _cosine_similarity(question_embedding, record.embedding))
        for record in knowledge_base
    ]
    scored_base.sort(key=lambda item: item[1], reverse=True)
    top_base_chunks = [text for text, _score in scored_base[:3]]

    file_chunk_records: list[ChunkRecord] = []
    for file in uploaded_files:
        if not file.filename:
            continue

        content = await file.read()
        if len(content) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=400,
                detail=f"File '{file.filename}' exceeds {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB limit.",
            )

        raw_text = _extract_text_from_file(file.filename, content).strip()
        if not raw_text:
            continue

        chunks = _split_text_to_chunks(raw_text, chunk_size=300)
        for chunk in chunks:
            try:
                embedding = await _get_embedding(
                    text=chunk,
                    embeddings_url=config["embeddings_url"],
                    model_uri=config["embeddings_model_uri"],
                    iam_token=iam_token,
                    folder_id=config["folder_id"],
                )
            except Exception as exc:
                raise HTTPException(status_code=502, detail=f"File embedding error: {exc}") from exc
            file_chunk_records.append(ChunkRecord(text=chunk, embedding=embedding))

    top_file_chunks: list[str] = []
    if file_chunk_records:
        scored_files = [
            (record.text, _cosine_similarity(question_embedding, record.embedding))
            for record in file_chunk_records
        ]
        scored_files.sort(key=lambda item: item[1], reverse=True)
        top_file_chunks = [text for text, _score in scored_files[:3]]

    combined_chunks: list[str] = []
    for chunk in [*top_base_chunks, *top_file_chunks]:
        if chunk not in combined_chunks:
            combined_chunks.append(chunk)

    context = "\n".join(f"- {chunk}" for chunk in combined_chunks)
    user_prompt = (
        f"Контекст:\n{context}\n\n"
        f"Вопрос: {question}\n"
        "Ответь кратко одним-двумя предложениями."
    )

    try:
        answer = await _ask_llm(
            completion_url=config["completion_url"],
            iam_token=iam_token,
            folder_id=config["folder_id"],
            model_uri=config["completion_model_uri"],
            user_prompt=user_prompt,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Chat error: {exc}") from exc

    return AskResponse(answer=answer or "Не удалось получить ответ.", top_chunks=combined_chunks)
