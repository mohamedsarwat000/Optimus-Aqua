from fastapi import APIRouter, HTTPException

from app.db import get_db
from app.models import Field, FieldCreate

router = APIRouter()


@router.get("", response_model=list[Field])
async def list_fields() -> list[Field]:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT id, name, crop_type, area, specs, planting_date FROM fields ORDER BY id ASC"
        )
        rows = await cursor.fetchall()
        return [Field(**dict(row)) for row in rows]


@router.post("", response_model=Field)
async def create_field(payload: FieldCreate) -> Field:
    async with get_db() as db:
        cursor = await db.execute(
            "INSERT INTO fields (name, crop_type, area, specs, planting_date) VALUES (?, ?, ?, ?, ?)",
            (payload.name, payload.crop_type, payload.area, payload.specs,
             payload.planting_date.isoformat() if payload.planting_date else None),
        )
        await db.commit()
        return Field(id=cursor.lastrowid, **payload.model_dump())


@router.put("/{field_id}", response_model=Field)
async def update_field(field_id: int, payload: FieldCreate) -> Field:
    async with get_db() as db:
        cursor = await db.execute(
            "UPDATE fields SET name = ?, crop_type = ?, area = ?, specs = ?, "
            "planting_date = CASE WHEN ? THEN ? ELSE planting_date END WHERE id = ? "
            "RETURNING id, name, crop_type, area, specs, planting_date",
            (payload.name, payload.crop_type, payload.area, payload.specs,
             "planting_date" in payload.model_fields_set,
             payload.planting_date.isoformat() if payload.planting_date else None, field_id),
        )
        row = await cursor.fetchone()
        await cursor.close()
        await db.commit()
        if row is None:
            raise HTTPException(status_code=404, detail="الحقل غير موجود")
        return Field(**dict(row))


@router.delete("/{field_id}")
async def delete_field(field_id: int) -> dict[str, bool]:
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM fields WHERE id = ?", (field_id,))
        await db.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="الحقل غير موجود")
        return {"deleted": True}
