from fastapi import APIRouter

from app.db import get_db
from app.models import Report

router = APIRouter()


@router.get("", response_model=list[Report])
async def list_reports(day_number: int | None = None) -> list[Report]:
    async with get_db() as db:
        if day_number is not None:
            cursor = await db.execute(
                "SELECT id, day_number, summary, water_plan_json, has_gap, created_at, calendar_date, next_day_instruction "
                "FROM reports WHERE calendar_date IS NULL AND day_number = ? ORDER BY id DESC",
                (day_number,),
            )
        else:
            cursor = await db.execute(
                "SELECT id, day_number, summary, water_plan_json, has_gap, created_at, calendar_date, next_day_instruction "
                "FROM reports ORDER BY calendar_date IS NULL, calendar_date DESC, day_number DESC, id DESC"
            )
        rows = await cursor.fetchall()
        return [Report(**dict(row)) for row in rows]
