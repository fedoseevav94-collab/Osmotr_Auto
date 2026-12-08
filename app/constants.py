from __future__ import annotations

from enum import StrEnum


class Scenario(StrEnum):
    RETURN = "Сдача"
    TRANSFER = "Пересадка"
    ISSUE = "Выдача авто"
    PLANNED = "Плановый осмотр"
    ACCIDENT = "Осмотр после ДТП"
    TIRES = "Проверка резины"


class PhotoType(StrEnum):
    PLATE = "PLATE"
    DASHBOARD = "DASHBOARD"
    DAMAGE = "DAMAGE"
    TIRE = "TIRE"


class SessionStatus(StrEnum):
    DRAFT = "DRAFT"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


SCENARIO_MARKERS = {
    Scenario.RETURN: "сдал",
    Scenario.TRANSFER: "сдал",
    Scenario.ISSUE: "выдача",
    Scenario.PLANNED: "осмотр",
    Scenario.ACCIDENT: "осмотр ДТП",
    Scenario.TIRES: "резина",
}

STANDARD_SCENARIOS = (
    Scenario.RETURN,
    Scenario.TRANSFER,
    Scenario.ISSUE,
    Scenario.PLANNED,
    Scenario.ACCIDENT,
)
SURRENDER_SCENARIOS = {Scenario.RETURN, Scenario.TRANSFER}
DASHBOARD_SCENARIOS = SURRENDER_SCENARIOS | {Scenario.ISSUE}
KIT_SCENARIOS = SURRENDER_SCENARIOS | {Scenario.ISSUE}
TIRE_REQUIRED_SCENARIOS: set[Scenario] = {Scenario.TIRES}

DTP_LABELS = {
    "guilty": "водитель виноват",
    "not_guilty": "водитель не виноват",
    "unknown": "требуется уточнение",
}

SCORE_FIELDS = (
    ("body", "Кузовные элементы"),
    ("tech", "Техническое состояние"),
    ("wrap", "Оклейка"),
)
SCORE_FIELD_TITLES = dict(SCORE_FIELDS)
MONTHLY_SCORE_FIELDS = ("body", "wrap")
ALWAYS_SCORE_SCENARIO_FIELDS = {
    Scenario.RETURN: ("tech",),
    Scenario.TRANSFER: ("tech",),
}
SCORE_REFRESH_DAYS = 30

TIRE_TYPES = {
    "winter": "зимняя",
    "summer": "летняя",
    "mixed": "разная (зима/лето)",
}

PROBLEM_SCORE_THRESHOLD = 4

KIT_ITEMS = (
    ("jack", "Домкрат"),
    ("wrench", "Ключ"),
    ("spare", "Запаска"),
)
KIT_ITEM_TITLES = dict(KIT_ITEMS)

LAMP_ITEMS = (
    ("low", "Ближний"),
    ("high", "Дальний"),
    ("side", "Габариты"),
    ("turn", "Поворотник"),
    ("stop", "Стоп-сигнал"),
    ("other", "Другое"),
)
LAMP_ITEM_TITLES = dict(LAMP_ITEMS)

ROOF_LIGHT_ORANGE = "orange"
ROOF_LIGHT_REPLACING = "replacing"
ROOF_LIGHT_VALUES = {ROOF_LIGHT_ORANGE, ROOF_LIGHT_REPLACING}

TECH_SCORE_PROMPT_SURRENDER = "Техническое состояние (учтите жалобы водителя)"
