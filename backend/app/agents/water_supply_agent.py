from typing import Any

from app.agents.base import run_tool_agent
from app.agents.farm_field_agent import run_farm_field_agent
from app.agents.state import CycleState
from app.agents.variable_data_agent import run_variable_data_agent

SYSTEM_PROMPT = (
    "أنت تحسب كمية الماء التي يحتاجها كل حقل اليوم\n"
    "اسأل عن الطقس والتربة واحتياجات المحاصيل\n"
    "كل مليمتر من الماء فوق متر مربع يساوي لترا واحدا\n"
    "راع المطر والحرارة والهواء ورطوبة التربة\n"
    "إذا كان الماء من خزان فقارن المطلوب بالماء الموجود فعلا وراع موعد الملء\n"
    "إذا كان الماء من مضخة فاحسب ساعات العمل لكل حقل حسب معدل الضخ\n"
    "قل للمزارع بوضوح إذا كان الماء لا يكفي\n"
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "ask_variable_data_agent",
            "description": "سؤال وكيل البيانات المتغيرة عن الطقس والهواء والتربة لليوم.",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ask_farm_field_agent",
            "description": "سؤال وكيل المزرعة والحقول عن مصدر المياه والحقول وبيانات الفاو.",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
]


async def run_water_supply_agent(state: CycleState, question: str) -> str:
    async def ask_variable_data_agent(args: dict[str, Any]) -> dict[str, str]:
        q = args["question"]
        await state.emit("وكيل إمداد المياه", "وكيل البيانات المتغيرة", q)
        ans = await run_variable_data_agent(state, q)
        await state.emit("وكيل البيانات المتغيرة", "وكيل إمداد المياه", ans)
        return {"answer": ans}

    async def ask_farm_field_agent(args: dict[str, Any]) -> dict[str, str]:
        q = args["question"]
        await state.emit("وكيل إمداد المياه", "وكيل المزرعة والحقول", q)
        ans = await run_farm_field_agent(state, q)
        await state.emit("وكيل المزرعة والحقول", "وكيل إمداد المياه", ans)
        return {"answer": ans}

    return await run_tool_agent(
        system_prompt=SYSTEM_PROMPT,
        day_context=state.day_context,
        user_prompt=question,
        tools=TOOLS,
        tool_handlers={
            "ask_variable_data_agent": ask_variable_data_agent,
            "ask_farm_field_agent": ask_farm_field_agent,
        },
    )
