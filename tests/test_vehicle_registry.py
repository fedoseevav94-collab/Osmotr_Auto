from pathlib import Path

from openpyxl import Workbook

from app.vehicle_registry import read_vehicle_rows


def test_read_vehicle_registry_from_excel(tmp_path: Path):
    path = tmp_path / "cars.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["Марка", "Модель", "Номер", "Статус"])
    ws.append(["Kia", "Rio", "о917нх797", "Доступно"])
    wb.save(path)

    rows = read_vehicle_rows(path)

    assert rows == [
        {
            "plate_raw": "О917НХ797",
            "plate_normalized": "О917НХ797",
            "brand": "Kia",
            "model": "Rio",
            "status": "Доступно",
            "source": str(path),
        }
    ]


import pytest

from app.db import init_db, make_engine, make_sessionmaker, session_scope
from app.repository import InspectionRepository
from app.vehicle_registry import import_vehicle_registry


def _write(path: Path, plates: list[str]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(["Марка", "Модель", "Номер", "Статус"])
    for plate in plates:
        ws.append(["Kia", "K5", plate, "Аренда"])
    wb.save(path)


@pytest.mark.asyncio
async def test_import_replaces_previous_list_but_keeps_manual_plates(tmp_path: Path):
    path = tmp_path / "cars.xlsx"
    engine = make_engine("sqlite+aiosqlite:///:memory:")
    maker = make_sessionmaker(engine)
    await init_db(engine)

    _write(path, ["О917НХ797", "Е308СК761"])
    async with session_scope(maker) as session:
        assert await import_vehicle_registry(session, path) == 2
        await InspectionRepository(session).upsert_known_plate("А001АА777", "А001АА777", source="inspection")

    _write(path, ["Е308СК761", "С771СН761"])
    async with session_scope(maker) as session:
        assert await import_vehicle_registry(session, path) == 2
        values = set(await InspectionRepository(session).list_known_plate_values())

    assert values == {"Е308СК761", "С771СН761", "А001АА777"}


@pytest.mark.asyncio
async def test_import_removes_legacy_duplicates_and_old_sources(tmp_path: Path):
    path = tmp_path / "cars.xlsx"
    engine = make_engine("sqlite+aiosqlite:///:memory:")
    maker = make_sessionmaker(engine)
    await init_db(engine)

    async with session_scope(maker) as session:
        repo = InspectionRepository(session)
        # старая запись латиницей и запись из файла с другим путём
        await repo.upsert_known_plate("E258CA797", "E258CA797", source="/old/park_cars.xlsx")
        await repo.upsert_known_plate("Е258СА797", "Е258СА797", source="/old/park_cars.xlsx")

    _write(path, ["В258РВ172"])
    async with session_scope(maker) as session:
        repo = InspectionRepository(session)
        await import_vehicle_registry(session, path)
        values = await repo.list_known_plate_values()
        found = await repo.search_known_plates_by_digits("258")

    assert values == ["В258РВ172"]
    assert [row.plate_normalized for row in found] == ["В258РВ172"]
