from typing import Any

from app.agents.base import run_tool_agent
from app.agents.farm_field_agent import run_farm_field_agent
from app.agents.state import CycleState
from app.agents.variable_data_agent import run_variable_data_agent

SYSTEM_PROMPT = (
    "أنت وكيل إمداد المياه في نظام أوبتيموس أكوا (Optimus Aqua). أجب دائماً باللغة العربية. "
    "أولاً، اسأل وكيل البيانات المتغيرة عن طقس وهواء وتربة اليوم، "
    "واسأل وكيل المزرعة والحقول عن مصدر المياه والحقول واحتياجات الفاو لكل محصول. "
    "ملاحظة: 1 ملم من الماء على 1 متر مربع يساوي 1 لتر. عدّل الاحتياج المائي حسب الحرارة والرياح "
    "والرطوبة ورطوبة التربة والأمطار. "
    "إذا كان مصدر المياه 'container' (خزان)، فانتبه جيداً لثلاث قيم: "
    "1) daily_water_supply (سعة الخزان باللتر)، "
    "2) container_current_level (المستوى الحالي الفعلي للمياه في الخزان باللتر)، "
    "3) container_refill_period (فترة إعادة ملء الخزان: day=يومياً، week=أسبوعياً، month=شهرياً). "
    "احسب الكمية المطلوبة لكل حقل وقارنها بالمستوى الحالي المتاح في الخزان مع مراعاة موعد إعادة الملء، "
    "ووضّح بوضوح هل يوجد عجز مائي أو حاجة لترشيد الاستهلاك حتى موعد الملء القادم. "
    "إذا كان مصدر المياه 'pump' (مضخة/موتور)، فإن daily_water_supply هو معدل الضخ باللتر/ساعة: "
    "احسب عدد ساعات تشغيل المضخة لكل حقل وإجمالي الساعات، ووضّح إن كان هناك عجز أو ضغط تشغيل."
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
        user_prompt=question,
        tools=TOOLS,
        tool_handlers={
            "ask_variable_data_agent": ask_variable_data_agent,
            "ask_farm_field_agent": ask_farm_field_agent,
        },
    )
