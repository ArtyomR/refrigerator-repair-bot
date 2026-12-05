"""Конфигурация бота. Все секреты берутся из переменных окружения / .env."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent


def _env(name: str, default: str | None = None, required: bool = False) -> str:
    value = os.getenv(name, default)
    if required and (value is None or not str(value).strip()):
        raise RuntimeError(
            f"Отсутствует обязательная переменная окружения: {name}. "
            f"Заполните её в файле .env (см. .env.example)."
        )
    return "" if value is None else str(value).strip()


def _env_int(name: str, default: int) -> int:
    raw = _env(name, str(default))
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"Переменная {name} должна быть целым числом, получено: {raw!r}") from exc


@dataclass(frozen=True)
class Config:
    vk_group_token: str
    vk_group_id: int
    vk_api_version: str

    openrouter_api_key: str
    openrouter_base_url: str
    openrouter_models: list[str] = field(default_factory=list)

    knowledge_base_path: Path = field(default_factory=lambda: BASE_DIR / "База_знаний_Холод_мастер.xlsx")
    system_prompt_path: Path = field(default_factory=lambda: BASE_DIR / "system_prompt_sofia.md")
    leads_file: Path = field(default_factory=lambda: BASE_DIR / "leads.xlsx")

    max_user_message_length: int = 2000
    max_history_messages: int = 20
    llm_timeout_seconds: int = 30
    log_level: str = "INFO"

    @property
    def safe_summary(self) -> dict[str, str | int | list[str]]:
        """Сводка без секретов для логирования."""
        return {
            "vk_group_id": self.vk_group_id,
            "vk_api_version": self.vk_api_version,
            "openrouter_base_url": self.openrouter_base_url,
            "openrouter_models": self.openrouter_models,
            "knowledge_base_path": str(self.knowledge_base_path),
            "system_prompt_path": str(self.system_prompt_path),
            "leads_file": str(self.leads_file),
            "max_user_message_length": self.max_user_message_length,
            "max_history_messages": self.max_history_messages,
            "llm_timeout_seconds": self.llm_timeout_seconds,
            "log_level": self.log_level,
            "vk_group_token_set": bool(self.vk_group_token),
            "openrouter_api_key_set": bool(self.openrouter_api_key),
        }


def load_config(env_file: str | Path | None = None) -> Config:
    load_dotenv(dotenv_path=env_file or (BASE_DIR / ".env"), override=False)

    models = [
        m
        for m in [
            _env("OPENROUTER_MODEL_PRIMARY", "google/gemma-4-31b-it"),
            _env("OPENROUTER_MODEL_FALLBACK_1", "baidu/ernie-5.5-flash-preview:free"),
            _env("OPENROUTER_MODEL_FALLBACK_2", "inclusionai/ling-3.2-flash:free"),
        ]
        if m
    ]
    # Убираем дубликаты, сохраняя порядок
    seen: set[str] = set()
    deduped: list[str] = []
    for m in models:
        if m not in seen:
            seen.add(m)
            deduped.append(m)

    cfg = Config(
        vk_group_token=_env("VK_GROUP_TOKEN", required=True),
        vk_group_id=_env_int("VK_GROUP_ID", 0),
        vk_api_version=_env("VK_API_VERSION", "5.199"),
        openrouter_api_key=_env("OPENROUTER_API_KEY", required=True),
        openrouter_base_url=_env("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/"),
        openrouter_models=deduped,
        knowledge_base_path=(BASE_DIR / _env("KNOWLEDGE_BASE_PATH", "База_знаний_Холод_мастер.xlsx")).resolve(),
        system_prompt_path=(BASE_DIR / _env("SYSTEM_PROMPT_PATH", "system_prompt_sofia.md")).resolve(),
        leads_file=(BASE_DIR / _env("LEADS_FILE", "leads.xlsx")).resolve(),
        max_user_message_length=_env_int("MAX_USER_MESSAGE_LENGTH", 2000),
        max_history_messages=_env_int("MAX_HISTORY_MESSAGES", 20),
        llm_timeout_seconds=_env_int("LLM_TIMEOUT_SECONDS", 30),
        log_level=_env("LOG_LEVEL", "INFO").upper(),
    )

    if cfg.vk_group_id <= 0:
        raise RuntimeError("VK_GROUP_ID должен быть положительным целым числом.")
    if not cfg.openrouter_models:
        raise RuntimeError("Не задано ни одной модели OpenRouter.")
    if cfg.max_user_message_length < 100:
        raise RuntimeError("MAX_USER_MESSAGE_LENGTH слишком мал.")
    if cfg.max_history_messages < 2:
        raise RuntimeError("MAX_HISTORY_MESSAGES слишком мал.")
    if cfg.llm_timeout_seconds < 5:
        raise RuntimeError("LLM_TIMEOUT_SECONDS слишком мал.")

    return cfg


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    # Не даём библиотекам шуметь секретами/лишними деталями
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
