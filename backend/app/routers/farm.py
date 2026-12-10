from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.db import get_db, reset_history
from app.models import Farm

router = APIRouter()


class ResetFarmRequest(BaseModel):
    confirmed: Literal[True]


@router.post("/reset", status_code=204)
async def reset_farm(payload: ResetFarmRequest) -> Response:
    await reset_history(include_farm=True)
    return Response(status_code=204)


@router.get("", response_model=Farm)
async def get_farm() -> Farm:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT name, location, total_area, soil_type, specs, water_source_type, "
            "daily_water_supply, container_current_level, container_refill_period, "
            "irrigation_method, pump_available_hours "
            "FROM farm WHERE id = 1"
        )
        row = await cursor.fetchone()
        return Farm(**dict(row)) if row else Farm()


@router.put("", response_model=Farm)
async def update_farm(payload: Farm) -> Farm:
    async with get_db() as db:
        await db.execute(
            """
            UPDATE farm
            SET name = ?, location = ?, total_area = ?, soil_type = ?, specs = ?,
                water_source_type = ?, daily_water_supply = ?,
                container_current_level = ?, container_refill_period = ?,
                irrigation_method = ?, pump_available_hours = ?
            WHERE id = 1
            """,
            (
                payload.name,
                payload.location,
                payload.total_area,
                payload.soil_type,
                payload.specs,
                payload.water_source_type,
                payload.daily_water_supply,
                payload.container_current_level,
                payload.container_refill_period,
                payload.irrigation_method,
                payload.pump_available_hours,
            ),
        )
        await db.commit()
    return payload
