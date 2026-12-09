from typing import Any

from app.agents.base import run_tool_agent
from app.agents.state import CycleState
from app.data.fao_crops import get_crop_fao
from app.db import get_db

SYSTEM_PROMPT = (
    "أنت وكيل المزرعة والحقول. "
    "استخدم أداتك لجلب إعدادات المزرعة وجميع الحقول وبيانات منظمة الفاو (FAO) للمحاصيل. "
    "أجب دائماً باللغة العربية بوضوح مع ذكر المحصول والمساحة والاحتياج المائي لكل حقل."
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


async def run_farm_field_agent(state: CycleState, question: str) -> str:
    async def get_farm_and_fields(_: dict[str, Any]) -> dict[str, Any]:
        async with get_db() as db:
            farm_row = await (await db.execute("SELECT * FROM farm WHERE id = 1")).fetchone()
            field_rows = await (
                await db.execute("SELECT id, name, crop_type, area, specs FROM fields ORDER BY id ASC")
            ).fetchall()

        fields = []
        for row in field_rows:
            item = dict(row)
            item["fao"] = get_crop_fao(item["crop_type"])
            fields.append(item)

        await state.emit(
            "وكيل المزرعة والحقول",
            "النظام",
            f"تم تحميل بيانات المزرعة وعدد {len(fields)} حقل مع بيانات الفاو.",
        )
        return {"farm": dict(farm_row) if farm_row else {}, "fields": fields}

    return await run_tool_agent(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=question,
        tools=TOOLS,
        tool_handlers={"get_farm_and_fields": get_farm_and_fields},
    )
