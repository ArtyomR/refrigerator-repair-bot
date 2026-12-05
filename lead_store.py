"""Сохранение заявок в Excel."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from threading import Lock

from openpyxl import Workbook, load_workbook

logger = logging.getLogger(__name__)

HEADERS = [
    "Дата создания заявки",
    "Источник",
    "Имя клиента",
    "Телефон",
    "Мессенджер/контакт",
    "Адрес (город, район, улица, дом, квартира/офис, этаж, подъезд)",
    "Зона обслуживания",
    "Тип техники",
    "Марка",
    "Модель",
    "Симптомы/описание проблемы",
    "Прикреплены фото/видео",
    "Желаемая дата визита",
    "Желаемое время/интервал",
    "Срочность",
    "Тип клиента",
    "Нужны документы для юрлица",
    "Предварительная оценка/вилка по цене",
    "Статус записи",
    "Комментарий Софии",
    "Ответственный/менеджер",
    "VK user_id",
]


class LeadStore:
    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path
        self._lock = Lock()
        self._ensure_file()

    def _ensure_file(self) -> None:
        with self._lock:
            if self.file_path.exists():
                wb = load_workbook(self.file_path)
                ws = wb.active
                # Если файл есть, но заголовки не совпадают - не трогаем данные, только проверяем.
                existing = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]
                if existing != HEADERS:
                    logger.warning("Заголовки leads.xlsx отличаются от ожидаемых; новые записи будут добавляться по текущей схеме.")
                wb.close()
                return

            wb = Workbook()
            ws = wb.active
            ws.title = "Заявки"
            ws.append(HEADERS)
            wb.save(self.file_path)
            wb.close()
            logger.info("Создан файл заявок: %s", self.file_path)

    def append_lead(self, data: dict[str, str]) -> None:
        row = []
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        values = {"Дата создания заявки": now, "Источник": "ВКонтакте (чат-бот)", **data}
        for header in HEADERS:
            row.append(str(values.get(header, "") or "").strip())

        with self._lock:
            wb = load_workbook(self.file_path)
            ws = wb.active
            ws.append(row)
            wb.save(self.file_path)
            wb.close()
        logger.info("Заявка сохранена в Excel для VK user_id=%s", data.get("VK user_id", ""))

    @staticmethod
    def looks_like_confirmed_booking(text: str) -> bool:
        t = (text or "").lower()
        markers = ["записал", "записала вас", "оформил запись", "оформила запись", "заявку оформила", "заявку записала"]
        negatives = ["если всё верно, записываю", "записываю вас?", "могу записать", "давайте запишу"]
        if any(n in t for n in negatives):
            # Может быть подтверждение, но часто это вопрос; проверяем наличие явного подтверждения
            pass
        return any(m in t for m in markers) and "?" not in t[-40:]
