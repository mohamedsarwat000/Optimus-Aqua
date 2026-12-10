"""Compare four days of Smart Triage with and without Water Debt."""

from app.agents.allocation import WaterPlanItem, apply_debt, below_min, compute_debt, smart_triage
from app.routers.demo import FIELDS

AVAILABLE = 40000
DAYS = 4


def main() -> None:
    """Print the independent-day baseline and the rolling-history experiment."""
    without = smart_triage(FIELDS, AVAILABLE)
    print("BEFORE (three independent days, 40000 L/day)")
    for day in range(1, 4):
        print(f"Day {day}: tomato {without[1]} L, wheat {without[2]} L")

    history: list[list[WaterPlanItem]] = []
    totals = dict.fromkeys(without, 0)
    print("\nFOUR-DAY COMPARISON (40000 L/day)")
    print("day | field | need | without debt (liters, %) | with debt (liters, %) | debt (days of need) | status")
    for day in range(1, DAYS + 1):
        debt = compute_debt(history, totals)
        with_debt = smart_triage(apply_debt(FIELDS, debt), AVAILABLE)
        plan: list[WaterPlanItem] = []
        for field in FIELDS:
            field_id, need = field["id"], field["need"]
            allocated = with_debt[field_id]
            if allocated == 0:
                status = "⏸ deferred"
            elif below_min(allocated, need):
                status = "⚠ partial"
            elif allocated == need:
                status = "✅ full"
            else:
                status = "partial"
            print(
                f"{day} | {field['name']} | {need:g} | {without[field_id]}, {without[field_id] / need:.1%}"
                f" | {allocated}, {allocated / need:.1%} | {debt[field_id] / need:.1f} يوم | {status}"
            )
            totals[field_id] += allocated
            plan.append({"field_id": field_id, "needed_liters": need, "irrigate_liters": allocated})
        history.append(plan)

    print("\nFOUR-DAY TOTALS")
    print("field | total need (L) | without debt (liters, %) | with debt (liters, %)")
    for field in FIELDS:
        field_id = field["id"]
        need = field["need"] * DAYS
        baseline = without[field_id] * DAYS
        total = totals[field_id]
        print(f"{field['name']} | {need:g} | {baseline}, {baseline / need:.1%} | {total}, {total / need:.1%}")


if __name__ == "__main__":
    main()
