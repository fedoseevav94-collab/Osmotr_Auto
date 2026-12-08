from __future__ import annotations

from dataclasses import dataclass
from difflib import get_close_matches
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.repository import InspectionRepository
from app.utils import display_plate, normalize_plate


@dataclass(frozen=True)
class PlateHint:
    plate_normalized: str
    exact: bool


def _cell(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def read_vehicle_rows(path: Path) -> list[dict[str, str | None]]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = ws.iter_rows(values_only=True)
    headers = [_cell(value) for value in next(rows)]
    result: list[dict[str, str | None]] = []
    for values in rows:
        row = dict(zip(headers, values, strict=False))
        plate_raw = _cell(row.get("Номер"))
        if not plate_raw:
            continue
        plate_normalized = normalize_plate(plate_raw)
        if not plate_normalized:
            continue
        plate_display = display_plate(plate_normalized)
        result.append(
            {
                "plate_raw": plate_display,
                "plate_normalized": plate_normalized,
                "brand": _cell(row.get("Марка")),
                "model": _cell(row.get("Модель")),
                "status": _cell(row.get("Статус")),
                "source": str(path),
            }
        )
    return result


async def import_vehicle_registry(session: AsyncSession, path: Path) -> int:
    """Загрузить список парковых авто из Excel.

    Номера, которые раньше пришли из этого же файла, но в новой версии списка их нет,
    удаляются из подсказок. Номера, добавленные сотрудниками при осмотре, не трогаем.
    """
    repo = InspectionRepository(session)
    rows = read_vehicle_rows(path)
    for row in rows:
        await repo.upsert_known_plate(**row)
    if rows:
        await repo.delete_known_plates_not_in(str(path), {row["plate_normalized"] for row in rows})
    return len(rows)


async def plate_hint(session: AsyncSession, plate_normalized: str) -> PlateHint | None:
    repo = InspectionRepository(session)
    exact = await repo.get_known_plate(plate_normalized)
    if exact:
        return PlateHint(plate_normalized=plate_normalized, exact=True)

    known_values = await repo.list_known_plate_values()
    matches = get_close_matches(plate_normalized, known_values, n=1, cutoff=0.78)
    if matches:
        return PlateHint(plate_normalized=matches[0], exact=False)
    return None
