"""Primary/fallback LLM client abstraction."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()


def _first_non_empty(*values: str | None) -> str | None:
    for value in values:
        if value and value.strip():
            return value.strip()
    return None


@dataclass(slots=True)
class LLMClientConfig:
    oauth_token: str
    folder_id: str
    base_api_url: str
    model_uri: str
    fallback_model_uri: str
    iam_token_url: str = "https://iam.api.cloud.yandex.net/iam/v1/tokens"

    @property
    def completion_url(self) -> str:
        if self.base_api_url.endswith("/completion"):
            return self.base_api_url
        return f"{self.base_api_url.rstrip('/')}/completion"


class YandexLLMClient:
    def __init__(self, config: LLMClientConfig) -> None:
        self.config = config

    async def _fetch_iam_token(self) -> str:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.config.iam_token_url,
                json={"yandexPassportOauthToken": self.config.oauth_token},
            )
        response.raise_for_status()
        token = response.json().get("iamToken")
        if not token:
            raise RuntimeError("IAM response has no iamToken")
        return token

    async def ask(
        self,
        user_prompt: str,
        *,
        system_prompt: str,
        use_fallback: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 1200,
    ) -> str:
        model_uri = self.config.fallback_model_uri if use_fallback else self.config.model_uri
        iam_token = await self._fetch_iam_token()
        payload: dict[str, Any] = {
            "modelUri": model_uri,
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
                self.config.completion_url,
                headers={
                    "Authorization": f"Bearer {iam_token}",
                    "x-folder-id": self.config.folder_id,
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
    def from_env(cls) -> "YandexLLMClient":
        oauth_token = _first_non_empty(os.getenv("YANDEX_OAUTH_TOKEN"), os.getenv("PASSPORT_TOKEN"))
        folder_id = _first_non_empty(
            os.getenv("YANDEX_FOLDER_ID"),
            os.getenv("INDETIFIER_FOLDER"),
            os.getenv("IDENTIFIER_FOLDER"),
        )
        base_api_url = _first_non_empty(os.getenv("YANDEX_IMAGE_API_URL"), os.getenv("API_MODEL_API"))
        model_uri = _first_non_empty(os.getenv("API_MODEL_URI"), os.getenv("YANDEX_MODEL_URI"))
        fallback_model_uri = _first_non_empty(os.getenv("FALLBACK_MODEL_URI"), model_uri)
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
            missing.append("YANDEX_IMAGE_API_URL/API_MODEL_API")
        if not model_uri:
            missing.append("API_MODEL_URI/YANDEX_MODEL_URI")
        if missing:
            raise RuntimeError(f"Set env vars: {', '.join(missing)}")
        return cls(
            LLMClientConfig(
                oauth_token=oauth_token,
                folder_id=folder_id,
                base_api_url=base_api_url,
                model_uri=model_uri,
                fallback_model_uri=fallback_model_uri or model_uri,
                iam_token_url=iam_token_url or "https://iam.api.cloud.yandex.net/iam/v1/tokens",
            )
        )

