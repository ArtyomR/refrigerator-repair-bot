"""Клиент OpenRouter с fallback между моделями."""

from __future__ import annotations

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)


class LLMClientError(RuntimeError):
    pass


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        base_url: str,
        models: list[str],
        timeout_seconds: int = 30,
        app_name: str = "HolodMasterSofiaBot",
    ) -> None:
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY пуст.")
        if not models:
            raise ValueError("Список моделей пуст.")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.models = models
        self.timeout_seconds = timeout_seconds
        self.app_name = app_name
        self.session = requests.Session()

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            # Рекомендуемые OpenRouter заголовки; не содержат секретов.
            "X-Title": self.app_name,
        }

    def _extract_text(self, data: dict[str, Any]) -> str:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LLMClientError("Пустой choices в ответе модели.")
        message = choices[0].get("message", {})
        content = message.get("content", "")
        if isinstance(content, str):
            text = content.strip()
        elif isinstance(content, list):
            # Поддержка мультимодального формата content parts
            parts: list[str] = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    parts.append(str(part.get("text", "")))
            text = "\n".join(p for p in parts if p).strip()
        else:
            text = str(content).strip()
        if not text:
            raise LLMClientError("Модель вернула пустой ответ.")
        return text

    def generate(self, messages: list[dict[str, str]], temperature: float = 0.4, max_tokens: int = 700) -> str:
        last_error: Exception | None = None
        for idx, model in enumerate(self.models):
            try:
                response = self.session.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json={
                        "model": model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                    timeout=self.timeout_seconds,
                )

                if response.status_code >= 400:
                    # Не логируем тело целиком - там может быть лишнее; логируем код и модель.
                    body_preview = response.text[:300].replace(self.api_key, "***")
                    raise LLMClientError(
                        f"HTTP {response.status_code} от OpenRouter для модели {model}: {body_preview}"
                    )

                data = response.json()
                if isinstance(data, dict) and data.get("error"):
                    err = data["error"]
                    msg = err.get("message") if isinstance(err, dict) else str(err)
                    raise LLMClientError(f"Ошибка OpenRouter для {model}: {msg}")

                text = self._extract_text(data)
                if idx > 0:
                    logger.warning("Использована fallback-модель: %s", model)
                else:
                    logger.info("Ответ получен от модели: %s", model)
                return text

            except (requests.RequestException, ValueError, LLMClientError) as exc:
                last_error = exc
                logger.warning("Модель %s недоступна/ошибка: %s", model, exc)
                continue

        logger.error("Все модели OpenRouter недоступны.")
        raise LLMClientError("Все модели недоступны. Попробуйте позже.") from last_error
