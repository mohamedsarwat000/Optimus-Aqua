import json

from app.agents.base import run_tool_agent
from app.agents.farm_field_agent import IRRIGATION_RULES, load_farm_and_fields
from app.agents.farmer_memory import read_farmer_notes
from app.agents.state import CycleState, current_farm_date
from app.data.simulation_weather import get_simulated_day_data
from app.db import get_db

HISTORY_DAYS = 7
REVIEW_DAYS = 2

SYSTEM_PROMPT = (
    "احسب كمية الماء التي يحتاجها كل حقل اليوم قبل تقييدها بالمياه المتاحة\n"
    "كل مليمتر من الماء فوق متر مربع يساوي لترا واحدا\n"
    f"{IRRIGATION_RULES}"
    "راع المطر والحرارة ورطوبة التربة وطريقة الري المسجلة من البيانات المرفقة\n"
    "استخدم تاريخ المحاكاة وعمر المحصول ومرحلة نموه التقديرية لكل حقل لتعديل الاحتياج المرجعي مع بيانات اليوم\n"
    "لو المرحلة غير متاحة فلا تخترعها. لو الحقل قبل الزراعة أرجع صفر لري المحصول\n"
    "راع ملاحظات المزرعة والحقل ورسائل المزارع وملاحظات الصور المرتبطة بالحقل واليوم، واذكر ما أثّر على القرار\n"
    "مظهر النبات في صورة ملاحظة نوعية؛ لا تستخرج منها نسبة رطوبة أو كمية مياه من غير قياس\n"
    "قارن رطوبة التربة ومطر اليوم بالأيام السابقة قبل تحديد احتياج كل حقل\n"
    "استخدم خطط الأيام السابقة لمراجعة التوصيات والعجز السابق. الخطة لا تعني أن الري اتنفذ؛ لا تخصم كمية كانت مجرد توصية\n"
    "راع الملاحظات التي أبلغ فيها المزارع عن التنفيذ إذا ذكرت الحقل واليوم المقصود بوضوح. لا تحسب التنفيذ من الخطة أو من تاريخ تقويم غير مرتبط بالمحاكاة\n"
    "إذا كانت الرطوبة والمطر يكفيان لتأجيل الري، أرجع احتياج صفر وحدد مراجعة بعد يوم أو يومين حسب الطقس المحاكى المقبل\n"
    "إذا كانت طريقة الري مجهولة، لا تفترض طريقة أو كفاءة\n"
    "رد بسطرين قصيرين لكل حقل باللهجة المصرية. اذكر الاسم والمعرّف\n"
    "في السطر الأول اذكر المعلومة اللي وصلتك ومصدرها (المزارع، تقرير سابق، أو طقس ورطوبة المحاكاة) وأثرها على القرار\n"
    "مثلاً: المزارع قال إنه روى الحقل بـ ٥٠٠ لتر في يوم ٦، ورطوبة اليوم مناسبة، فهنأجل الري\n"
    "لو عرفنا التوصية فقط، قل إن التقرير وصّى بكمية ولم يتأكد التنفيذ. لا تقل إن الحقل أخذ كفايته بدون بيانات تدعم ذلك\n"
    "في السطر الثاني اذكر احتياج النهارده باللتر والإجراء: اروِ أو أجّل للموعد المقترح. اكتب صفر لو أجّلت\n"
)


async def load_irrigation_history(day_number: int, field_ids: set[int]) -> list[dict]:
    start_day = max(1, day_number - HISTORY_DAYS)
    async with get_db() as db:
        rows = await (
            await db.execute(
                "SELECT day_number, water_plan_json FROM reports "
                "WHERE calendar_date IS NULL AND day_number >= ? AND day_number < ? "
                "AND water_plan_json != '{}' ORDER BY day_number DESC, id DESC",
                (start_day, day_number),
            )
        ).fetchall()
    plans = {}
    for row in rows:
        day = row["day_number"]
        if day in plans:
            continue
        try:
            plan = json.loads(row["water_plan_json"])
        except (TypeError, ValueError):
            continue
        if isinstance(plan, dict) and isinstance(plan.get("fields"), list):
            plans[day] = [
                {
                    "field_id": field["field_id"],
                    "needed_liters": field.get("needed_liters"),
                    "recommended_liters": field.get("irrigate_liters"),
                }
                for field in plan["fields"]
                if isinstance(field, dict) and isinstance(field.get("field_id"), int)
                and field["field_id"] in field_ids
            ]
    return [
        {"day": day, "environment": get_simulated_day_data(day), "recommended_plan": plans.get(day)}
        for day in range(start_day, day_number)
    ]


async def run_water_supply_agent(state: CycleState, question: str) -> str:
    inputs = await load_farm_and_fields(state.day_number)
    if state.variable_data is None:
        state.variable_data = get_simulated_day_data(state.day_number)
    inputs["environment"] = state.variable_data
    inputs["farmer_reported_notes"] = await read_farmer_notes(current_farm_date(), state.day_number, {})
    inputs["previous_days"] = await load_irrigation_history(
        state.day_number, {field["id"] for field in inputs["fields"]}
    )
    inputs["upcoming_simulated_weather"] = [
        get_simulated_day_data(state.day_number + offset) for offset in range(1, REVIEW_DAYS + 1)
    ]
    plan_days = [str(entry["day"]) for entry in inputs["previous_days"] if entry["recommended_plan"]]
    reports = (
        f"وصلتني توصيات الري للأيام {', '.join(plan_days)}."
        if plan_days else "مفيش توصيات ري محفوظة للحقول في الأيام اللي راجعتها."
    )
    note_count = len(inputs["farmer_reported_notes"]["items"])
    notes = f"وصلني {note_count} من أحدث رسائل المزارع." if note_count else "مفيش رسائل محفوظة من المزارع."
    await state.emit(
        "وكيل إمداد المياه",
        "المنسق الرئيسي",
        f"{reports} {notes} هقارنهم برطوبة التربة والمطر في المحاكاة.",
    )
    return await run_tool_agent(
        system_prompt=SYSTEM_PROMPT,
        day_context=state.day_context,
        user_prompt=f"{question}\nبيانات المحاكاة:\n{json.dumps(inputs, ensure_ascii=False)}",
        tools=[],
        tool_handlers={},
        max_rounds=1,
    )
