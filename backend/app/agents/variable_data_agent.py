from typing import Any

from app.agents.base import run_tool_agent
from app.agents.state import CycleState
from app.data.simulation_weather import get_simulated_day_data

SYSTEM_PROMPT = (
    "أنت تشرح طقس اليوم وحالة التربة للمزارع\n"
    "اجلب بيانات يوم المحاكاة المحدد\n"
    "اذكر الحرارة والرطوبة والرياح والشمس والأكسجين وماء التربة والمطر بكلمات سهلة\n"
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_daily_environment_data",
            "description": "جلب بيانات الطقس والهواء والتربة ليوم المحاكاة الحالي (مخزنة مؤقتاً طوال الدورة).",
            "parameters": {"type": "object", "properties": {}},
        },
    }
]


async def run_variable_data_agent(state: CycleState, question: str) -> str:
    async def get_daily_environment_data(_: dict[str, Any]) -> dict[str, Any]:
        if state.variable_data is None:
            state.variable_data = get_simulated_day_data(state.day_number)
            await state.emit(
                "وكيل البيانات المتغيرة",
                "النظام",
                f"تم جلب وتخزين بيانات الطقس والهواء والتربة لليوم {state.day_number} مؤقتاً لهذه الدورة.",
            )
            return {"cached": False, "data": state.variable_data}

        await state.emit(
            "وكيل البيانات المتغيرة",
            "النظام",
            f"تم إرجاع بيانات اليوم {state.day_number} من الذاكرة المؤقتة دون إعادة الجلب.",
        )
        return {"cached": True, "data": state.variable_data}

    return await run_tool_agent(
        system_prompt=SYSTEM_PROMPT,
        day_context=state.day_context,
        user_prompt=question,
        tools=TOOLS,
        tool_handlers={"get_daily_environment_data": get_daily_environment_data},
    )
