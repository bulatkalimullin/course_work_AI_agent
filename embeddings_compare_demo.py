"""Минимальный классовый клиент для запросов в Yandex GPT."""

import asyncio
import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()


def _first_non_empty(*values: str | None) -> str | None:
    for value in values:
        if value and value.strip():
            return value.strip()
    return None


class YandexGPTClient:
    """Клиент только для отправки chat/completion запросов в Yandex GPT."""

    def __init__(
        self,
        oauth_token: str,
        folder_id: str,
        model_uri: str,
        completion_url: str,
        iam_token_url: str = "https://iam.api.cloud.yandex.net/iam/v1/tokens",
    ) -> None:
        self.oauth_token = oauth_token
        self.folder_id = folder_id
        self.model_uri = model_uri
        self.completion_url = self._normalize_completion_url(completion_url)
        self.iam_token_url = iam_token_url

    @staticmethod
    def _normalize_completion_url(base_url: str) -> str:
        if base_url.endswith("/completion"):
            return base_url
        return f"{base_url.rstrip('/')}/completion"

    async def _fetch_iam_token(self) -> str:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.iam_token_url,
                json={"yandexPassportOauthToken": self.oauth_token},
            )
        response.raise_for_status()
        payload = response.json()
        token = payload.get("iamToken")
        if not token:
            raise RuntimeError("IAM response has no iamToken")
        return token

    async def ask(
        self,
        user_prompt: str,
        system_prompt: str = "Ты полезный ассистент. Отвечай кратко и по делу.",
        temperature: float = 0.1,
        max_tokens: int = 600,
    ) -> str:
        iam_token = await self._fetch_iam_token()
        payload: dict[str, Any] = {
            "modelUri": self.model_uri,
            "completionOptions": {
                "stream": False,
                "temperature": temperature,
                "maxTokens": str(max_tokens),
            },
            "messages": [
                {"role": "system", "text": system_prompt},
                {"role": "user", "text": user_prompt},
            ],
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                self.completion_url,
                headers={
                    "Authorization": f"Bearer {iam_token}",
                    "x-folder-id": self.folder_id,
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

    @classmethod
    def from_env(cls) -> "YandexGPTClient":
        oauth_token = _first_non_empty(
            os.getenv("YANDEX_OAUTH_TOKEN"),
            os.getenv("PASSPORT_TOKEN"),
        )
        folder_id = _first_non_empty(
            os.getenv("YANDEX_FOLDER_ID"),
            os.getenv("INDETIFIER_FOLDER"),
            os.getenv("IDENTIFIER_FOLDER"),
        )
        completion_url = _first_non_empty(
            os.getenv("YANDEX_IMAGE_API_URL"),
            os.getenv("API_MODEL_API"),
        )
        model_uri = _first_non_empty(
            os.getenv("API_MODEL_URI"),
            os.getenv("YANDEX_MODEL_URI"),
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
        if not completion_url:
            missing.append("YANDEX_IMAGE_API_URL/API_MODEL_API")
        if not model_uri:
            missing.append("API_MODEL_URI/YANDEX_MODEL_URI")
        if missing:
            raise RuntimeError(f"Set env vars: {', '.join(missing)}")

        return cls(
            oauth_token=oauth_token,
            folder_id=folder_id,
            model_uri=model_uri,
            completion_url=completion_url,
            iam_token_url=iam_token_url,
        )


async def main() -> None:
    client = YandexGPTClient.from_env()
    response = await client.ask("Объясни в двух предложениях, что такое event-driven architecture.")
    print(response or "[пустой ответ]")


if __name__ == "__main__":
    asyncio.run(main())
