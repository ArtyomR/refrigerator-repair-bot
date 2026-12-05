"""Точка входа: запуск VK чат-бота «София» (Холод мастер)."""

from __future__ import annotations

import logging

from config import load_config, setup_logging
from vk_bot import VKBot


def main() -> None:
    config = load_config()
    setup_logging(config.log_level)
    logger = logging.getLogger(__name__)
    logger.info("Запуск бота с конфигурацией: %s", config.safe_summary)

    bot = VKBot(config)
    bot.run_forever()


if __name__ == "__main__":
    main()
