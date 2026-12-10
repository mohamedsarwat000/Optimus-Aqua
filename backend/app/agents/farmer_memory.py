from datetime import date
from typing import Any

from app.db import get_db, history_write

PAGE_SIZE = 8


async def remember_farmer_message(
    message: str, today: date, simulation_day: int | None, *, generation: int | None = None
) -> None:
    text = message.strip()
    if not text:
        return
    async with history_write(generation) as db:
        await db.execute(
            "INSERT INTO farmer_chat_notes (calendar_date, simulation_day, message) VALUES (?, ?, ?)",
            (today.isoformat(), simulation_day, text),
        )


def archive_tool(name: str, description: str) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {
                    "before_id": {
                        "type": "integer", "minimum": 1,
                        "description": "مرّر next_before_id من النتيجة السابقة لاستكمال عرض الأقدم.",
                    },
                    "search": {
                        "type": "string",
                        "description": "كلمة من النص مثل اسم الحقل، أو اتركها فارغة لعرض كل الأرشيف.",
                    },
                },
            },
        },
    }


REPORT_ARCHIVE_TOOL = archive_tool(
    "get_report_archive",
    "اقرأ أرشيف التقارير المتاحة لهذا اليوم من الأحدث للأقدم. استخدم البحث للوصول إلى تقرير قديم.",
)
FARMER_NOTES_TOOL = archive_tool(
    "get_farmer_notes",
    "ابحث في كلام المزارع المحفوظ تلقائياً، بما فيه ملاحظات الحقول والري الذي أبلغ عن تنفيذه.",
)


async def read_report_archive(
    today: date, up_to_simulation_day: int | None, args: dict[str, Any]
) -> dict[str, Any]:
    return await _read_page(
        """SELECT id, day_number, calendar_date, summary, water_plan_json, has_gap,
                  next_day_instruction, created_at
           FROM reports WHERE
           ((calendar_date IS NOT NULL AND calendar_date <= ?)
            OR (calendar_date IS NULL AND (? IS NULL OR day_number <= ?)))""",
        (today.isoformat(), up_to_simulation_day, up_to_simulation_day),
        "summary || ' ' || next_day_instruction",
        args,
    )


async def read_farmer_notes(
    today: date, up_to_simulation_day: int | None, args: dict[str, Any]
) -> dict[str, Any]:
    return await _read_page(
        """SELECT id, calendar_date, simulation_day, message, created_at
           FROM farmer_chat_notes WHERE calendar_date <= ?
           AND (simulation_day IS NULL OR ? IS NULL OR simulation_day <= ?)""",
        (today.isoformat(), up_to_simulation_day, up_to_simulation_day),
        "message",
        args,
    )


async def _read_page(
    query: str, scope: tuple, search_columns: str, args: dict[str, Any]
) -> dict[str, Any]:
    search = str(args.get("search") or "").strip()
    before_id = args.get("before_id")
    if before_id is not None and (type(before_id) is not int or before_id < 1):
        return {"error": "استخدم رقم next_before_id من الصفحة السابقة."}
    async with get_db() as db:
        rows = await (await db.execute(
            f"{query} AND (? IS NULL OR id < ?) AND instr({search_columns}, ?) > 0 "
            "ORDER BY id DESC LIMIT ?",
            (*scope, before_id, before_id, search, PAGE_SIZE + 1),
        )).fetchall()
    items = [dict(row) for row in rows[:PAGE_SIZE]]
    return {"items": items, "next_before_id": items[-1]["id"] if len(rows) > PAGE_SIZE else None}
