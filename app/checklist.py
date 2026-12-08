"""Чек-лист выдачи/сдачи: лампочки, комплект (домкрат, ключ, запаска), шашка.

Здесь только чистые функции без Telegram и БД, чтобы их было легко тестировать.
"""

from __future__ import annotations

from datetime import datetime

from app.constants import (
    KIT_ITEMS,
    LAMP_ITEM_TITLES,
    LAMP_ITEMS,
    ROOF_LIGHT_ORANGE,
    ROOF_LIGHT_REPLACING,
)
from app.models import InspectionSession
from app.utils import user_display


def lamps_issues_text(selected: list[str], other_text: str | None = None) -> str:
    """Текст «что не горит» из отмеченных кнопок и строки «Другое»."""
    parts = [LAMP_ITEM_TITLES[code].lower() for code, _ in LAMP_ITEMS if code in selected and code != "other"]
    other = (other_text or "").strip()
    if other:
        parts.append(other)
    return ", ".join(parts)


def missing_kit_titles(inspection: InspectionSession) -> list[str]:
    return [title.lower() for code, title in KIT_ITEMS if getattr(inspection, f"kit_{code}") is False]


def kit_is_filled(inspection: InspectionSession) -> bool:
    return all(getattr(inspection, f"kit_{code}") is not None for code, _ in KIT_ITEMS)


def lamps_line(inspection: InspectionSession) -> str | None:
    if inspection.lamps_ok is None:
        return None
    if inspection.lamps_ok:
        return "Лампочки: ✅ все горят"
    return f"Лампочки: ❌ не горит: {inspection.lamps_issues or '-'}"


def kit_line(inspection: InspectionSession) -> str | None:
    if not kit_is_filled(inspection):
        return None
    missing = missing_kit_titles(inspection)
    if not missing:
        return "Комплект: ✅ домкрат, ключ, запаска"
    return "Комплект: ❌ нет: " + ", ".join(missing)


def roof_light_line(inspection: InspectionSession) -> str | None:
    who = user_display(inspection.telegram_username, inspection.telegram_name)
    if inspection.roof_light == ROOF_LIGHT_ORANGE:
        return f"Шашка: 🟠 оранжевая — подтвердил {who}"
    if inspection.roof_light == ROOF_LIGHT_REPLACING:
        return f"Шашка: 🟡 жёлтая / нет — меняет {who}, ответственность за штраф на нём"
    return None


def kit_mismatch_text(issue: InspectionSession | None, current: InspectionSession) -> str | None:
    """Что было при выдаче, но нет при сдаче. None, если сравнивать не с чем или всё совпало."""
    if issue is None or not kit_is_filled(issue) or not kit_is_filled(current):
        return None
    lost = [
        title.lower()
        for code, title in KIT_ITEMS
        if getattr(issue, f"kit_{code}") is True and getattr(current, f"kit_{code}") is False
    ]
    if not lost:
        return None
    when = issue.completed_at.strftime("%d.%m") if issue.completed_at else "-"
    who = user_display(issue.telegram_username, issue.telegram_name)
    return f"При выдаче {when} ({who}) было, при сдаче нет: " + ", ".join(lost)


def issue_missing_in_bot(
    previous_return_at: datetime | None,
    last_issue_at: datetime | None,
    first_checklist_issue_at: datetime | None,
) -> bool:
    """Машину сдают, а с прошлой сдачи её не выдавали через бота.

    Проверяем только когда прошлая сдача была уже после первой выдачи по новому
    чек-листу: до запуска чек-листа выдачи в боте почти не проводили, и без этого
    условия каждая первая сдача дала бы ложную пометку.
    """
    if previous_return_at is None or first_checklist_issue_at is None:
        return False
    if previous_return_at < first_checklist_issue_at:
        return False
    return last_issue_at is None or last_issue_at < previous_return_at


def kit_issue_for_comparison(
    last_issue: InspectionSession | None,
    previous_return_at: datetime | None,
) -> InspectionSession | None:
    """Выдача, с которой сравниваем комплект: только если она была после прошлой сдачи."""
    if last_issue is None or last_issue.completed_at is None:
        return None
    if previous_return_at is not None and last_issue.completed_at < previous_return_at:
        return None
    return last_issue
