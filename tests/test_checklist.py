from datetime import datetime

import pytest

from app.checklist import (
    issue_missing_in_bot,
    kit_issue_for_comparison,
    kit_line,
    kit_mismatch_text,
    lamps_issues_text,
    lamps_line,
    roof_light_line,
)
from app.constants import Scenario
from app.db import init_db, make_engine, make_sessionmaker, session_scope
from app.handlers import apply_return_checks, last_return_info, toggle_code
from app.keyboards import kit_select_keyboard, lamps_select_keyboard, roof_light_keyboard
from app.models import InspectionSession
from app.publisher import build_summary
from app.repository import InspectionRepository


def make(scenario=Scenario.ISSUE, **kwargs) -> InspectionSession:
    values = dict(
        id=1,
        telegram_user_id=1,
        telegram_username="manager",
        scenario=scenario.value,
        status="COMPLETED",
        plate_normalized="О917НХ797",
        has_damage=False,
        kit_jack=True,
        kit_wrench=True,
        kit_spare=True,
        photos=[],
    )
    values.update(kwargs)
    return InspectionSession(**values)


def test_lamps_issues_text_keeps_order_and_other():
    assert lamps_issues_text(["stop", "turn"]) == "поворотник, стоп-сигнал"
    assert lamps_issues_text(["turn", "other"], "подсветка номера") == "поворотник, подсветка номера"


def test_checklist_lines():
    inspection = make(lamps_ok=True, roof_light="orange")
    assert lamps_line(inspection) == "Лампочки: ✅ все горят"
    assert kit_line(inspection) == "Комплект: ✅ домкрат, ключ, запаска"
    assert roof_light_line(inspection) == "Шашка: 🟠 оранжевая — подтвердил @manager"

    inspection = make(lamps_ok=False, lamps_issues="поворотник", kit_spare=False, roof_light="replacing")
    assert lamps_line(inspection) == "Лампочки: ❌ не горит: поворотник"
    assert kit_line(inspection) == "Комплект: ❌ нет: запаска"
    assert "меняет @manager, ответственность за штраф на нём" in roof_light_line(inspection)


def test_issue_summary_contains_checklist():
    summary = build_summary(make(lamps_ok=True, roof_light="orange"))
    assert "выдача" in summary.split("\n")[0]
    assert "Лампочки: ✅ все горят" in summary
    assert "Комплект: ✅ домкрат, ключ, запаска" in summary
    assert "Шашка: 🟠 оранжевая" in summary


def test_return_summary_shows_mismatch_and_missing_issue():
    inspection = make(
        Scenario.RETURN,
        tech_score=5,
        kit_spare=False,
        kit_mismatch="При выдаче 01.12 (@manager) было, при сдаче нет: запаска",
        issue_not_in_bot=True,
    )
    summary = build_summary(inspection)
    assert "Комплект: ❌ нет: запаска" in summary
    assert "❗ Недокомплект: При выдаче 01.12" in summary
    assert "⚠️ Выдача этой машины не проводилась в боте" in summary
    assert "Замечания водителя" not in summary
    assert "Лампочки" not in summary


def test_kit_mismatch_only_for_items_lost_since_issue():
    issue = make(completed_at=datetime(2026, 12, 1, 10), kit_spare=True, kit_jack=False)
    current = make(Scenario.RETURN, kit_spare=False, kit_jack=False)
    assert kit_mismatch_text(issue, current) == "При выдаче 01.12 (@manager) было, при сдаче нет: запаска"
    assert kit_mismatch_text(issue, make(Scenario.RETURN)) is None
    assert kit_mismatch_text(None, current) is None


def test_kit_issue_must_be_after_previous_return():
    issue = make(completed_at=datetime(2026, 12, 1))
    assert kit_issue_for_comparison(issue, datetime(2026, 11, 30)) is issue
    assert kit_issue_for_comparison(issue, datetime(2026, 12, 2)) is None
    assert kit_issue_for_comparison(issue, None) is issue


def test_issue_missing_in_bot():
    start = datetime(2026, 12, 9)
    # до запуска чек-листа не отмечаем
    assert not issue_missing_in_bot(datetime(2026, 12, 5), None, start)
    assert not issue_missing_in_bot(datetime(2026, 12, 10), None, None)
    # первая сдача машины в боте — сравнивать не с чем
    assert not issue_missing_in_bot(None, None, start)
    # после прошлой сдачи выдачи не было
    assert issue_missing_in_bot(datetime(2026, 12, 10), None, start)
    assert issue_missing_in_bot(datetime(2026, 12, 10), datetime(2026, 12, 9, 12), start)
    # выдача была после прошлой сдачи
    assert not issue_missing_in_bot(datetime(2026, 12, 10), datetime(2026, 12, 11), start)


def test_toggle_and_keyboards_mark_selected():
    assert toggle_code([], "turn") == ["turn"]
    assert toggle_code(["turn", "stop"], "turn") == ["stop"]
    lamps = [b.text for row in lamps_select_keyboard(["turn"]).inline_keyboard for b in row]
    assert "✅ Поворотник" in lamps and lamps[-1] == "Готово"
    kit = [b.text for row in kit_select_keyboard([]).inline_keyboard for b in row]
    assert kit == ["Домкрат", "Ключ", "Запаска", "Готово"]
    roof = [b.text for row in roof_light_keyboard().inline_keyboard for b in row]
    assert roof == ["🟠 Оранжевая", "🟡 Жёлтая / нет — меняю"]


def test_last_return_info():
    last = make(Scenario.RETURN, tech_score=3, tech_comment="стучит подвеска", completed_at=datetime(2026, 12, 5))
    assert last_return_info(last) == "ℹ️ Последняя сдача 05.12: техника 3/5 — «стучит подвеска»"
    assert last_return_info(None) == ""


async def _add(repo: InspectionRepository, scenario: Scenario, completed_at: datetime, **kwargs) -> InspectionSession:
    inspection = await repo.create_session(1, "manager", "Менеджер")
    inspection.scenario = scenario.value
    inspection.plate_normalized = "О917НХ797"
    inspection.status = "COMPLETED"
    inspection.completed_at = completed_at
    for key, value in kwargs.items():
        setattr(inspection, key, value)
    await repo.session.flush()
    return inspection


@pytest.mark.asyncio
async def test_apply_return_checks_against_database():
    engine = make_engine("sqlite+aiosqlite:///:memory:")
    maker = make_sessionmaker(engine)
    await init_db(engine)

    full_kit = dict(kit_jack=True, kit_wrench=True, kit_spare=True)
    async with session_scope(maker) as session:
        repo = InspectionRepository(session)
        await _add(repo, Scenario.ISSUE, datetime(2026, 12, 9, 10), roof_light="orange", lamps_ok=True, **full_kit)
        await _add(repo, Scenario.RETURN, datetime(2026, 12, 10, 10), **full_kit)
        current = await _add(repo, Scenario.RETURN, datetime(2026, 12, 12, 10), kit_jack=True, kit_wrench=True, kit_spare=False)
        current.status = "DRAFT"
        current.completed_at = None
        await apply_return_checks(repo, current)
        # между сдачами 10.12 и сегодняшней выдачи в боте не было
        assert current.issue_not_in_bot is True
        assert current.kit_mismatch is None

    async with session_scope(maker) as session:
        repo = InspectionRepository(session)
        await _add(repo, Scenario.ISSUE, datetime(2026, 12, 11, 10), roof_light="orange", lamps_ok=True, **full_kit)
        current = await _add(repo, Scenario.RETURN, datetime(2026, 12, 12, 10), kit_jack=True, kit_wrench=True, kit_spare=False)
        current.status = "DRAFT"
        current.completed_at = None
        await apply_return_checks(repo, current)
        assert current.issue_not_in_bot is None
        assert current.kit_mismatch == "При выдаче 11.12 (@manager) было, при сдаче нет: запаска"
