from datetime import date, timedelta
from itertools import accumulate
from typing import Any

from app.agents.base import run_tool_agent
from app.agents.state import CycleState
from app.data.fao_crops import get_crop_fao
from app.db import get_db

# FAO indicative stage lengths, scaled to each crop's configured demo cycle.
# https://www.fao.org/4/s2022e/s2022e07.htm (table 7)
STAGE_LENGTHS = {
    "wheat": (15, 25, 50, 30),
    "potato": (25, 30, 30, 20),
    "tomato": (30, 40, 40, 25),
    "corn": (20, 35, 40, 30),
}
GROWTH_STAGES = ("بداية النمو", "تطور النمو", "منتصف الموسم", "أواخر الموسم")
IRRIGATION_RULES = (
    "المساحات في النظام بالمتر المربع دائمًا. لا تسأل عن وحدة المساحة. احسب كميات المياه باللتر.\n"
    "كل حقل يتبع طريقة الري الحالية للمزرعة. drip يعني تنقيط، sprinkler يعني رش، surface يعني غمر.\n"
    "لو الطريقة مسجّلة للمزرعة استخدمها لكل الحقول، حتى لو لم تُذكر في ملاحظات الحقل. "
    "لو الطريقة ناقصة اسأل عنها مرة واحدة للمزرعة.\n"
)


def simulation_field_growth(fields: list[dict[str, Any]], day_number: int) -> dict[str, Any]:
    """Use the earliest planting as simulation day one and describe each crop's age."""
    planting_dates = {
        field["id"]: date.fromisoformat(field["planting_date"])
        for field in fields if field.get("planting_date")
    }
    start = min(planting_dates.values(), default=None)
    offset = max(0, day_number - 1)
    simulation_date = (
        start + timedelta(days=offset) if start and offset <= (date.max - start).days else None
    )
    growth = {}
    for field in fields:
        planted = planting_dates.get(field["id"])
        age = (simulation_date - planted).days if planted and simulation_date else None
        stage = None
        if age is not None and age < 0:
            stage = "قبل الزراعة"
        elif age is not None:
            crop = field["crop_type"].lower()
            reference = STAGE_LENGTHS.get(crop)
            profile = get_crop_fao(crop)
            if reference and profile:
                cycle = profile["cycle_days"]
                stage = next(
                    (name for name, end in zip(GROWTH_STAGES, accumulate(reference))
                     if age * sum(reference) < end * cycle),
                    "بعد نهاية دورة المحاكاة للمحصول",
                )
        growth[field["id"]] = {"crop_age_days": age, "estimated_growth_stage": stage}
    return {
        "simulation_date": simulation_date.isoformat() if simulation_date else None,
        "field_growth": growth,
    }


def farm_irrigation_context(farm: dict[str, Any]) -> dict[str, Any]:
    if not farm:
        return {}
    data = dict(farm)
    data["area_unit"] = "m2"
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


def field_irrigation_context(field: dict[str, Any], farm: dict[str, Any]) -> dict[str, Any]:
    """Expose fixed area units and the inherited farm irrigation method to agents."""
    return field | {"area_unit": "m2", "irrigation_method": farm.get("irrigation_method")}


SYSTEM_PROMPT = (
    "أنت تساعد المزارع في معرفة احتياج كل حقل من الماء\n"
    "اجلب بيانات المزرعة والحقول والمحاصيل\n"
    "اذكر اسم المحصول ومساحة الحقل وكمية الماء التي يحتاجها\n"
    f"{IRRIGATION_RULES}"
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


async def load_farm_and_fields(day_number: int) -> dict[str, Any]:
    async with get_db() as db:
        farm_row = await (await db.execute("SELECT * FROM farm WHERE id = 1")).fetchone()
        field_rows = await (
            await db.execute("SELECT id, name, crop_type, area, specs, planting_date FROM fields ORDER BY id ASC")
        ).fetchall()
    farm = farm_irrigation_context(dict(farm_row)) if farm_row else {}
    fields = [
        field_irrigation_context(dict(row), farm) | {"fao": get_crop_fao(row["crop_type"])}
        for row in field_rows
    ]
    context = simulation_field_growth(fields, day_number)
    for field in fields:
        field.update(context["field_growth"][field["id"]])
    return {"farm": farm, "fields": fields, "simulation_date": context["simulation_date"]}


async def run_farm_field_agent(state: CycleState, question: str) -> str:
    async def get_farm_and_fields(_: dict[str, Any]) -> dict[str, Any]:
        data = await load_farm_and_fields(state.day_number)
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
