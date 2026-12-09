import json
from typing import Any

from app.agents.base import run_tool_agent
from app.agents.farm_field_agent import run_farm_field_agent
from app.agents.state import CycleState
from app.agents.variable_data_agent import run_variable_data_agent
from app.agents.water_supply_agent import run_water_supply_agent
from app.db import get_db

ORCHESTRATOR_PROMPT = (
    "أنت الوكيل المنسق الرئيسي لمزرعة ذكية. أجب دائماً باللغة العربية البسيطة والمباشرة المناسبة للمزارع.\n"
    "قم بإدارة دورة الري اليومية بالخطوات التالية:\n"
    "1. راجع تقرير اليوم السابق (إن وجد) باستخدام get_previous_report.\n"
    "2. اسأل وكيل البيانات المتغيرة عن حالة الطقس والهواء والتربة اليوم.\n"
    "3. اسأل وكيل إمداد المياه لحساب خطة المياه لكل حقل اليوم.\n"
    "4. احفظ التقرير النهائي باستخدام save_daily_report مع توضيح حالة اليوم وكمية المياه أو ساعات المضخة "
    "لكل حقل وهل يوجد عجز مائي أم لا.\n"
    "اجعل التقرير مختصراً وواضحاً وسهل الفهم للمزارع مع ذكر الوحدات."
)

ORCHESTRATOR_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_previous_report",
            "description": "جلب آخر تقرير محفوظ من الأيام السابقة.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ask_variable_data_agent",
            "description": "سؤال وكيل البيانات المتغيرة عن الطقس والهواء والتربة اليوم.",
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
            "description": "سؤال وكيل المزرعة والحقول عن تفاصيل المزرعة والحقول.",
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
            "name": "ask_water_supply_agent",
            "description": "سؤال وكيل إمداد المياه لحساب توزيع المياه أو ساعات تشغيل المضخة لكل حقل.",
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
            "name": "save_daily_report",
            "description": "حفظ التقرير اليومي النهائي في قاعدة البيانات.",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {"type": "string", "description": "نص التقرير اليومي باللغة العربية للمزارع."},
                    "water_plan_json": {
                        "type": "string",
                        "description": "ملخص JSON لكمية المياه أو ساعات المضخة لكل حقل.",
                    },
                    "has_gap": {"type": "boolean", "description": "صحيح إذا كان هناك عجز في المياه."},
                },
                "required": ["summary", "water_plan_json", "has_gap"],
            },
        },
    },
]


async def run_orchestrator_cycle(state: CycleState) -> dict[str, Any]:
    await state.emit("المنسق الرئيسي", "النظام", f"بدء دورة المحاكاة لليوم {state.day_number}.")

    async def get_previous_report(_: dict[str, Any]) -> dict[str, Any]:
        async with get_db() as db:
            row = await (
                await db.execute(
                    "SELECT id, day_number, summary, has_gap, created_at FROM reports "
                    "WHERE day_number < ? ORDER BY day_number DESC, id DESC LIMIT 1",
                    (state.day_number,),
                )
            ).fetchone()
        return dict(row) if row else {"message": "لا يوجد تقرير سابق."}

    async def ask_variable_data_agent(args: dict[str, Any]) -> dict[str, str]:
        q = args["question"]
        await state.emit("المنسق الرئيسي", "وكيل البيانات المتغيرة", q)
        ans = await run_variable_data_agent(state, q)
        await state.emit("وكيل البيانات المتغيرة", "المنسق الرئيسي", ans)
        return {"answer": ans}

    async def ask_farm_field_agent(args: dict[str, Any]) -> dict[str, str]:
        q = args["question"]
        await state.emit("المنسق الرئيسي", "وكيل المزرعة والحقول", q)
        ans = await run_farm_field_agent(state, q)
        await state.emit("وكيل المزرعة والحقول", "المنسق الرئيسي", ans)
        return {"answer": ans}

    async def ask_water_supply_agent(args: dict[str, Any]) -> dict[str, str]:
        q = args["question"]
        await state.emit("المنسق الرئيسي", "وكيل إمداد المياه", q)
        ans = await run_water_supply_agent(state, q)
        await state.emit("وكيل إمداد المياه", "المنسق الرئيسي", ans)
        return {"answer": ans}

    async def save_daily_report(args: dict[str, Any]) -> dict[str, Any]:
        summary = args["summary"]
        water_plan_json = args.get("water_plan_json", "{}")
        has_gap = bool(args.get("has_gap", False))

        async with get_db() as db:
            cursor = await db.execute(
                "INSERT INTO reports (day_number, summary, water_plan_json, has_gap) VALUES (?, ?, ?, ?)",
                (state.day_number, summary, water_plan_json, int(has_gap)),
            )
            await db.commit()
            row = await (
                await db.execute(
                    "SELECT id, day_number, summary, water_plan_json, has_gap, created_at "
                    "FROM reports WHERE id = ?",
                    (cursor.lastrowid,),
                )
            ).fetchone()

        report = dict(row)
        report["has_gap"] = bool(report["has_gap"])
        state.saved_report = report
        await state.emit("المنسق الرئيسي", "النظام", f"تم حفظ تقرير اليوم {state.day_number} في قاعدة البيانات.")
        return report

    final_text = await run_tool_agent(
        system_prompt=ORCHESTRATOR_PROMPT,
        user_prompt=f"قم بإدارة تحليل الري اليومي وإعداد التقرير لليوم {state.day_number}.",
        tools=ORCHESTRATOR_TOOLS,
        tool_handlers={
            "get_previous_report": get_previous_report,
            "ask_variable_data_agent": ask_variable_data_agent,
            "ask_farm_field_agent": ask_farm_field_agent,
            "ask_water_supply_agent": ask_water_supply_agent,
            "save_daily_report": save_daily_report,
        },
        max_rounds=10,
    )

    if state.saved_report is None:
        state.saved_report = await save_daily_report(
            {"summary": final_text, "water_plan_json": "{}", "has_gap": False}
        )

    await state.emit("المنسق الرئيسي", "المزارع", state.saved_report["summary"])
    return state.saved_report


async def chat_with_orchestrator_agent(message: str, day_number: int | None = None) -> str:
    async with get_db() as db:
        farm_row = await (await db.execute("SELECT * FROM farm WHERE id = 1")).fetchone()
        field_rows = await (await db.execute("SELECT * FROM fields ORDER BY id ASC")).fetchall()
        if day_number is not None:
            report_rows = await (
                await db.execute(
                    "SELECT day_number, summary, has_gap, created_at FROM reports "
                    "WHERE day_number = ? ORDER BY id DESC LIMIT 5",
                    (day_number,),
                )
            ).fetchall()
        else:
            report_rows = await (
                await db.execute(
                    "SELECT day_number, summary, has_gap, created_at FROM reports "
                    "ORDER BY day_number DESC, id DESC LIMIT 5"
                )
            ).fetchall()

    context = {
        "farm": dict(farm_row) if farm_row else {},
        "fields": [dict(r) for r in field_rows],
        "recent_reports": [dict(r) for r in report_rows],
    }

    system_prompt = (
        "أنت الوكيل المنسق الرئيسي لمساعدة المزارع في فهم حالة مزرعته وحقوله وتقارير الري اليومية. "
        "أجب دائماً باللغة العربية البسيطة والواضحة مع ذكر الوحدات.\n\n"
        f"بيانات المزرعة الحالية:\n{json.dumps(context, ensure_ascii=False)}"
    )
    return await run_tool_agent(
        system_prompt=system_prompt,
        user_prompt=message,
        tools=[],
        tool_handlers={},
        max_rounds=1,
    )
