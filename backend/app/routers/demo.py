"""Compare proportional and triage allocation on a fixed farm."""

from typing import Any

from fastapi import APIRouter

from app.agents.allocation import (
    MIN_FRACTION,
    AllocationItem,
    below_min,
    explain,
    proportional_split,
    triage_with_deferrals,
)

router = APIRouter()

FIELDS: list[AllocationItem] = [
    {"id": 1, "name": "طماطم", "need": 40000, "priority": 0.85, "can_defer": False},
    {"id": 2, "name": "قمح", "need": 60000, "priority": 0.50, "can_defer": True},
]
SCENARIOS = [(100000, "كفاية"), (80000, "نقص بسيط"), (40000, "نقص شديد")]


def describe_scenario(available: int, label: str) -> dict[str, Any]:
    """Build a comparison shared by the endpoint and the CLI."""
    total_need = int(sum(item["need"] for item in FIELDS))
    total_min = int(sum(item["need"] * MIN_FRACTION for item in FIELDS))
    case = 1 if available >= total_need else 2 if available >= total_min else 3
    normal = proportional_split(FIELDS, available)
    smart, deferred_ids = triage_with_deferrals(FIELDS, available)
    fully_deferred_ids = {item["id"] for item in FIELDS if smart[item["id"]] == 0 and item["need"] > 0}
    fields = []
    for item in FIELDS:
        field_id = item["id"]
        need = item["need"]
        normal_liters, smart_liters = normal[field_id], smart[field_id]
        fields.append({
            "id": field_id,
            "name": item["name"],
            "need": need,
            "normal": {
                "liters": normal_liters,
                "pct": round(normal_liters / need * 100, 1),
                "below_min": below_min(normal_liters, need),
            },
            "smart": {
                "liters": smart_liters,
                "pct": round(smart_liters / need * 100, 1),
                "below_min": below_min(smart_liters, need),
                "deferred": field_id in fully_deferred_ids,
                "partial": field_id in deferred_ids and smart_liters > 0,
            },
            "reason_ar": explain(item, smart_liters, case, fully_deferred_ids if smart_liters >= need else deferred_ids),
        })
    normal_below = sum(field["normal"]["below_min"] for field in fields)
    smart_harmed = sum(field["smart"]["below_min"] and not field["smart"]["deferred"] for field in fields)
    summary = f"النظام العادي ضرّ {normal_below} حقل. نظامنا ضرّ {smart_harmed}"
    if fully_deferred_ids:
        summary += f"، وأجّل {len(fully_deferred_ids)} بقرار مبرر"
    return {
        "label": label,
        "available_liters": available,
        "case": case,
        "total_need": total_need,
        "total_min": total_min,
        "fields": fields,
        "summary_ar": f"{summary}.",
    }


@router.get("/triage")
def compare_triage(available: int | None = None) -> list[dict[str, Any]] | dict[str, Any]:
    """Return the preset scenarios or a comparison for a custom budget."""
    if available is not None:
        return describe_scenario(available, "مخصص")
    return [describe_scenario(budget, label) for budget, label in SCENARIOS]
