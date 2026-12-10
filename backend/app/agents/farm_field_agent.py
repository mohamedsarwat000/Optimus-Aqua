from typing import Any

from app.agents.base import run_tool_agent
from app.agents.state import CycleState
from app.data.fao_crops import get_crop_fao
from app.db import get_db


def farm_irrigation_context(farm: dict[str, Any]) -> dict[str, Any]:
    if not farm:
        return {}
    data = dict(farm)
    supply = data.pop("daily_water_supply")
    if data["water_source_type"] == "pump":
        data.pop("container_current_level")
        data.pop("container_refill_period")
        hours = data["pump_available_hours"]
        data["pump_flow_liters_per_hour"] = supply if supply > 0 else None
        data["available_water_liters"] = (
            0 if hours == 0 else supply * hours if hours is not None and supply > 0 else None
        )
    else:
        data.pop("pump_available_hours")
        data["container_capacity_liters"] = supply if supply > 0 else None
        data["available_water_liters"] = data.pop("container_current_level")
    return data


SYSTEM_PROMPT = (
    "أنت تساعد المزارع في معرفة احتياج كل حقل من الماء\n"
    "اجلب بيانات المزرعة والحقول والمحاصيل\n"
    "اذكر اسم المحصول ومساحة الحقل وكمية الماء التي يحتاجها\n"
    "اذكر طريقة الري المسجلة فقط. إذا كانت مجهولة، وضّح أن الكمية تقديرية ولا تفترض طريقة الري\n"
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_farm_and_fields",
            "description": "جلب إعدادات المزرعة والحقول ومتطلبات محاصيلها حسب منظمة الفاو.",
            "parameters": {"type": "object", "properties": {}},
        },
    }
]


async def load_farm_and_fields() -> dict[str, Any]:
    async with get_db() as db:
        farm_row = await (await db.execute("SELECT * FROM farm WHERE id = 1")).fetchone()
        field_rows = await (
            await db.execute("SELECT id, name, crop_type, area, specs FROM fields ORDER BY id ASC")
        ).fetchall()
    fields = [dict(row) | {"fao": get_crop_fao(row["crop_type"])} for row in field_rows]
    farm = farm_irrigation_context(dict(farm_row)) if farm_row else {}
    return {"farm": farm, "fields": fields}


async def run_farm_field_agent(state: CycleState, question: str) -> str:
    async def get_farm_and_fields(_: dict[str, Any]) -> dict[str, Any]:
        data = await load_farm_and_fields()
        await state.emit(
            "وكيل المزرعة والحقول",
            "النظام",
            f"تم تحميل بيانات المزرعة وعدد {len(data['fields'])} حقل مع بيانات الفاو.",
        )
        return data

    return await run_tool_agent(
        system_prompt=SYSTEM_PROMPT,
        day_context=state.day_context,
        user_prompt=question,
        tools=TOOLS,
        tool_handlers={"get_farm_and_fields": get_farm_and_fields},
    )
