import asyncio
import json
from math import floor
from random import Random

import pytest
from fastapi.testclient import TestClient

from app.agents import orchestrator_agent
from app.agents.allocation import (
    CROP_PROFILES,
    apply_debt,
    below_min,
    can_defer_for,
    chronic_shortage_days,
    compute_debt,
    priority_for,
    proportional_split,
    smart_triage,
    weighted_fill,
)
from app.agents.orchestrator_agent import FieldWaterNeed, irrigation_recommendation
from app.agents.state import CycleState
from app.config import settings
from app.data.fao_crops import FAO_CROPS
from app.db import get_db, init_db
from app.main import app
from app.routers.demo import FIELDS, compare_triage
from demo_triage import main


def test_demo_comparisons():
    enough, mild, severe = compare_triage()
    assert [scenario["case"] for scenario in (enough, mild, severe)] == [1, 2, 3]
    assert [field["smart"]["liters"] for field in enough["fields"]] == [40000, 60000]
    assert [field["normal"]["liters"] for field in mild["fields"]] == [32000, 48000]
    assert [field["normal"]["pct"] for field in mild["fields"]] == [80.0, 80.0]
    tomato, wheat = mild["fields"]
    assert tomato["smart"]["liters"] >= 24000
    assert wheat["smart"]["liters"] >= 36000
    assert tomato["smart"]["pct"] > wheat["smart"]["pct"]
    assert tomato["smart"]["liters"] + wheat["smart"]["liters"] == 80000
    assert [field["normal"]["liters"] for field in severe["fields"]] == [16000, 24000]
    assert all(field["normal"]["below_min"] for field in severe["fields"])
    assert [field["smart"]["liters"] for field in severe["fields"]] == [40000, 0]
    assert severe["fields"][1]["smart"]["deferred"]
    assert severe["fields"][1]["smart"]["below_min"]
    assert severe["fields"][0]["reason_ar"] == "طماطم: محصول حساس للعطش، فاخد احتياجه كامل بالأولوية."
    assert severe["summary_ar"] == "النظام العادي ضرّ 2 حقل. نظامنا ضرّ 0، وأجّل 1 بقرار مبرر."
    assert enough["summary_ar"] == mild["summary_ar"] == "النظام العادي ضرّ 0 حقل. نظامنا ضرّ 0."


@pytest.mark.parametrize("available", [-10, 0, 33333, 80000, 100000, 200000])
def test_proportional_split_uses_old_formula(available):
    total = sum(item["need"] for item in FIELDS)
    ratio = min(1, max(0, available) / total)
    assert proportional_split(FIELDS, available) == {
        item["id"]: floor(item["need"] * ratio) for item in FIELDS
    }


def test_leftover_goes_back_to_deferred_field():
    scenario = compare_triage(50000)
    tomato, wheat = scenario["fields"]
    assert tomato["smart"]["liters"] == 40000
    assert tomato["reason_ar"] == "طماطم: خد احتياجه كامل."
    assert wheat["smart"]["liters"] == 10000
    assert wheat["smart"]["partial"] and not wheat["smart"]["deferred"]
    assert wheat["reason_ar"] == "قمح: خد الباقي بس، يكمل بكرة."
    assert scenario["summary_ar"] == "النظام العادي ضرّ 2 حقل. نظامنا ضرّ 1."


@pytest.mark.parametrize(("available", "flag"), [("40000", "⏸"), ("50000", "❌")])
def test_cli_flags_deferred_and_harmed_fields(monkeypatch, capsys, available, flag):
    monkeypatch.setattr("sys.argv", ["demo_triage.py", available])
    main()
    wheat = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("قمح |"))
    assert wheat.split(" | ")[4] == flag


def test_zero_unknown_fractional_and_negative_inputs():
    items = [
        {"id": 1, "need": 0, "priority": 0.9, "can_defer": True},
        {"id": 2, "need": 10.9, "priority": 0, "can_defer": False},
    ]
    assert proportional_split(items[:1], 100) == {1: 0}
    assert smart_triage(items, 5) == {1: 0, 2: 5}
    assert smart_triage(items, 0) == smart_triage(items, -1) == {1: 0, 2: 0}
    assert smart_triage(items, None) == {1: 0, 2: 10}
    assert not below_min(0, 0)


def test_weighted_fill_redistributes_at_caps_and_falls_back_to_equal_shares():
    assert weighted_fill({1: 0.0, 2: 0.0}, {1: 1, 2: 20}, {1: 9, 2: 1}, 10) == {1: 1, 2: 9}
    assert weighted_fill({1: 0.0, 2: 0.0}, {1: 20, 2: 20}, {1: 0, 2: 0}, 10) == {1: 5, 2: 5}


def test_deferral_tie_breaks_by_id():
    items = [
        {"id": 2, "need": 100, "priority": 0.5, "can_defer": True},
        {"id": 1, "need": 100, "priority": 0.5, "can_defer": True},
    ]
    assert smart_triage(items, 80) == smart_triage(list(reversed(items)), 80) == {1: 0, 2: 80}


def test_crop_priority_and_deferral():
    assert priority_for("tomato", 40000, 10000) > priority_for("wheat", 40000, 10000)
    assert priority_for("  TOMATO  ", 40000, 10000) == pytest.approx(0.78)
    assert priority_for("winter wheat", 40000, 10000) == priority_for("wheat", 40000, 10000)
    assert can_defer_for("winter WHEAT")
    assert not can_defer_for("tomato")
    assert priority_for("tomato", 40000, None) == priority_for("tomato", 40000, 0) == pytest.approx(0.63)
    assert priority_for("tomato", 40000, 100) == pytest.approx(0.93)


@pytest.mark.parametrize("crop_type", ["unknown", None, ""])
def test_unknown_crop_uses_default_profile(crop_type):
    assert priority_for(crop_type, 8000, 2000) == priority_for("default", 8000, 2000)
    assert not can_defer_for(crop_type)


def test_catalog_crops_have_explicit_profiles():
    assert FAO_CROPS.keys() <= CROP_PROFILES.keys()
    for crop in FAO_CROPS:
        assert 0 <= priority_for(crop, 40000, 10000) <= 1
        assert can_defer_for(crop) is CROP_PROFILES[crop]["can_defer"]
    assert CROP_PROFILES["corn"] == {"sensitivity": 0.5, "can_defer": True}


def test_smart_triage_invariants_for_500_random_cases():
    random = Random(215)
    for _ in range(500):
        items = [
            {
                "id": i,
                "need": random.randint(0, 100000) / 10,
                "priority": random.randint(0, 10) / 10,
                "can_defer": random.choice([True, False]),
            }
            for i in range(random.randrange(1, 21))
        ]
        total_need = sum(item["need"] for item in items)
        available = random.randint(0, floor(total_need * 1.2))
        allocation = smart_triage(items, available)
        assert set(allocation) == {item["id"] for item in items}
        assert all(isinstance(allocation[item["id"]], int) and
                   0 <= allocation[item["id"]] <= item["need"] for item in items)
        allocated = sum(allocation.values())
        assert allocated <= available
        assert 0 <= min(available, total_need) - allocated <= len(items)


def test_demo_endpoint(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "demo-test.db"))
    with TestClient(app) as client:
        result = client.get("/demo/triage")
        custom = client.get("/demo/triage", params={"available": 50000})
    assert result.status_code == custom.status_code == 200
    assert len(result.json()) == 3
    for scenario in result.json():
        assert set(scenario) == {
            "label", "available_liters", "case", "total_need", "total_min", "fields", "summary_ar"
        }
        for field in scenario["fields"]:
            assert set(field) == {"id", "name", "need", "normal", "smart", "reason_ar"}
            assert set(field["normal"]) == {"liters", "pct", "below_min"}
            assert set(field["smart"]) == {"liters", "pct", "below_min", "deferred", "partial"}
            assert field["reason_ar"]
    assert custom.json()["label"] == "مخصص"
    assert custom.json()["fields"][1]["smart"]["partial"]


@pytest.mark.parametrize("available", [5000, None])
@pytest.mark.parametrize("field_meta", [None, {1: {"crop_type": "tomato", "area": 10000}}])
def test_irrigation_recommendation_without_shortage_matches_old_output(available, field_meta):
    farm = {"available_water_liters": available, "pump_flow_liters_per_hour": 1000, "irrigation_method": "drip"}
    fields = {1: "طماطم", 2: "قمح"}
    needs = [FieldWaterNeed(field_id=1, liters=1500.9), FieldWaterNeed(field_id=2, liters=0, review_in_days=2)]
    requested = sum(need.liters for need in needs)
    has_gap = available is not None and requested > max(0, available)
    ratio = max(0, available) / requested if has_gap else 1
    old_liters = [floor(need.liters * ratio) for need in needs]
    plan = {
        "fields": [
            {"field_id": 1, "field": "طماطم", "needed_liters": 1500.9, "irrigate_liters": old_liters[0],
             "pump_minutes": 90, "review_day": None},
            {"field_id": 2, "field": "قمح", "needed_liters": 0.0, "irrigate_liters": old_liters[1],
             "pump_minutes": None, "review_day": 6},
        ],
        "available_liters": available,
    }
    summary = "ري النهارده:\nطماطم: افتح الري لـ 1.5 م³ (حوالي 90 دقيقة بالمضخة).\nقمح: ما تفتحش الري النهارده. راجع الرطوبة في اليوم 6."
    if available is None:
        summary += "\nاتأكد إن المياه تكفي قبل التشغيل."
    assert irrigation_recommendation(farm, fields, needs, 4, field_meta=field_meta) == (
        summary, json.dumps(plan, ensure_ascii=False), has_gap
    )


def test_irrigation_recommendation_shortage_preserves_plan_keys():
    _, encoded, has_gap = irrigation_recommendation(
        {"available_water_liters": 80000, "irrigation_method": "drip"},
        {1: "طماطم", 2: "قمح"},
        [FieldWaterNeed(field_id=1, liters=40000), FieldWaterNeed(field_id=2, liters=60000)],
        1,
    )
    plan = json.loads(encoded)
    assert has_gap is True
    assert sum(field["irrigate_liters"] for field in plan["fields"]) <= 80000
    assert [field["irrigate_liters"] for field in plan["fields"]] == [34000, 46000]
    for field in plan["fields"]:
        assert set(field) == {"field_id", "field", "needed_liters", "irrigate_liters", "pump_minutes", "review_day"}


@pytest.mark.parametrize("available", [40000, 80000])
def test_irrigation_recommendation_uses_crop_metadata(available):
    farm = {"available_water_liters": available, "irrigation_method": "drip"}
    fields = {1: "طماطم", 2: "قمح"}
    needs = [FieldWaterNeed(field_id=1, liters=40000), FieldWaterNeed(field_id=2, liters=60000)]
    field_meta = {1: {"crop_type": "tomato", "area": 10000}, 2: {"crop_type": "wheat", "area": 15000}}

    _, encoded, has_gap = irrigation_recommendation(farm, fields, needs, 1, field_meta=field_meta)
    plans = json.loads(encoded)["fields"]
    tomato, wheat = [field["irrigate_liters"] for field in plans]
    assert has_gap is True
    assert tomato + wheat <= available
    for field in plans:
        assert set(field) == {"field_id", "field", "needed_liters", "irrigate_liters", "pump_minutes", "review_day"}
    if available == 40000:
        assert (tomato, wheat) == (40000, 0)
    else:
        assert tomato / 40000 > wheat / 60000

    legacy = irrigation_recommendation(farm, fields, needs, 1)
    assert irrigation_recommendation(farm, fields, needs, 1, field_meta=None) == legacy
    expected = [20000, 20000] if available == 40000 else [34000, 46000]
    assert [field["irrigate_liters"] for field in json.loads(legacy[1])["fields"]] == expected


def test_irrigation_recommendation_preserves_fallback_for_one_missing_field(monkeypatch):
    captured = []

    def capture(items, available):
        captured.extend(items)
        return smart_triage(items, available)

    monkeypatch.setattr("app.agents.orchestrator_agent.smart_triage", capture)
    irrigation_recommendation(
        {"available_water_liters": 40000},
        {1: "طماطم", 2: "قمح"},
        [FieldWaterNeed(field_id=1, liters=40000), FieldWaterNeed(field_id=2, liters=60000)],
        1,
        field_meta={1: {"crop_type": "tomato", "area": 10000}},
    )
    assert captured[0]["priority"] == pytest.approx(0.78)
    assert captured[1] == {"id": 2, "need": 60000, "priority": 0.6, "can_defer": False}


def test_compute_debt_respects_window_and_ignores_surplus_and_missing_fields():
    history = [
        [{"field_id": 1, "needed_liters": 900, "irrigate_liters": 0}],
        [{"field_id": 1, "needed_liters": 100, "irrigate_liters": 60}],
        [{"field_id": 1, "needed_liters": 100, "irrigate_liters": 120}],
        [{"field_id": 2, "needed_liters": 0, "irrigate_liters": 0},
         {"field_id": 4, "needed_liters": 100, "irrigate_liters": 0}],
    ]
    assert compute_debt(history, [1, 2, 3]) == {1: 40, 2: 0, 3: 0}
    assert compute_debt(history, [1], window=1) == {1: 0}
    assert compute_debt(history, [1], window=0) == {1: 0}
    assert compute_debt([], [1]) == {1: 0}


def test_chronic_shortage_days_counts_only_the_recent_consecutive_shortages():
    shortage = [{"field_id": 1, "needed_liters": 100, "irrigate_liters": 40}]
    enough = [{"field_id": 1, "needed_liters": 100, "irrigate_liters": 100}]
    zero_need = [{"field_id": 1, "needed_liters": 0, "irrigate_liters": 0}]
    assert chronic_shortage_days([], False) == 0
    assert chronic_shortage_days([], True) == 1
    assert chronic_shortage_days([shortage, shortage], False) == 0
    assert chronic_shortage_days([shortage], True) == 2
    assert chronic_shortage_days([shortage, shortage], True) == 3
    assert chronic_shortage_days([shortage, enough, shortage], True) == 2
    assert chronic_shortage_days([shortage, enough], True) == 1
    assert chronic_shortage_days([shortage, zero_need], True) == 1
    assert chronic_shortage_days([shortage, []], True) == 1
    assert chronic_shortage_days([shortage] * 10, True) == 8
    assert chronic_shortage_days([shortage] * 3, True, max_lookback=1) == 2
    assert chronic_shortage_days([shortage], True, max_lookback=0) == 1


def test_irrigation_recommendation_appends_only_the_chronic_shortage_alert():
    fields = {1: "Tomato"}
    needs = [FieldWaterNeed(field_id=1, liters=100)]
    farm = {"available_water_liters": 50}
    original = irrigation_recommendation(farm, fields, needs, 3)
    assert irrigation_recommendation(farm, fields, needs, 3, shortage_days=0) == original
    assert irrigation_recommendation(farm, fields, needs, 3, shortage_days=1) == original

    for days, alert in [
        (2, "تنبيه: المياه ناقصة يومين ورا بعض. فكّر في مصدر إضافي."),
        (3, "تنبيه: المياه ناقصة 3 أيام ورا بعض. المصدر الحالي مش كفاية، محتاج مصدر مياه إضافي."),
    ]:
        assert irrigation_recommendation(farm, fields, needs, 3, shortage_days=days) == (
            f"{original[0]}\n{alert}", original[1], original[2],
        )

    for available in (100, None):
        farm = {"available_water_liters": available}
        assert irrigation_recommendation(farm, fields, needs, 3, shortage_days=5) == (
            irrigation_recommendation(farm, fields, needs, 3)
        )


def test_apply_debt_copies_items_and_caps_the_priority_boost():
    items = [*FIELDS, {**FIELDS[0], "id": 3, "need": 0}]
    adjusted = apply_debt(items, {2: 120000, 3: 500})
    assert adjusted == [items[0], {**items[1], "priority": 0.7, "can_defer": False}, items[2]]
    assert all(original is not copy for original, copy in zip(items, adjusted))
    assert items[1]["priority"] == 0.5 and items[1]["can_defer"] is True
    assert apply_debt(FIELDS, {2: 30000})[1]["priority"] == 0.6


def test_debt_shares_the_shortfall_over_four_days():
    history = []
    allocations = []
    baseline = smart_triage(FIELDS, 40000)
    assert baseline == {1: 40000, 2: 0}
    for _ in range(4):
        debt = compute_debt(history, [1, 2])
        allocation = smart_triage(apply_debt(FIELDS, debt), 40000)
        assert sum(allocation.values()) <= 40000
        allocations.append(allocation)
        history.append([
            {"field_id": field["id"], "needed_liters": field["need"], "irrigate_liters": allocation[field["id"]]}
            for field in FIELDS
        ])
    assert allocations[0] == baseline
    assert allocations[1][2] > 0 and allocations[1][1] < 40000
    assert sum(day[2] for day in allocations) > 4 * baseline[2]
    assert all(before[field_id] or after[field_id]
               for before, after in zip(allocations, allocations[1:]) for field_id in baseline)


def test_debt_preserves_report_shape_and_defaults():
    farm = {"available_water_liters": 40000, "irrigation_method": "drip"}
    fields = {1: "طماطم", 2: "قمح"}
    needs = [FieldWaterNeed(field_id=1, liters=40000), FieldWaterNeed(field_id=2, liters=60000)]
    metadata = {1: {"crop_type": "tomato", "area": 10000}, 2: {"crop_type": "wheat", "area": 15000}}
    previous = irrigation_recommendation(farm, fields, needs, 2, field_meta=metadata)
    assert irrigation_recommendation(farm, fields, needs, 2, field_meta=metadata, debt_by_id=None) == previous
    assert irrigation_recommendation(farm, fields, needs, 2, field_meta=metadata, debt_by_id={}) == previous
    result = irrigation_recommendation(farm, fields, needs, 2, field_meta=metadata, debt_by_id={2: 60000})
    assert isinstance(result, tuple) and len(result) == 3
    assert result[2] is True
    old_plan = json.loads(previous[1])
    plan = json.loads(result[1])
    assert set(plan) == set(old_plan)
    assert old_plan["fields"][1]["irrigate_liters"] == 0
    assert plan["fields"][1]["irrigate_liters"] > 0
    assert [set(field) for field in plan["fields"]] == [set(field) for field in old_plan["fields"]]


def test_coordinator_reads_three_saved_days_across_gaps(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "debt-test.db"))

    async def fake_supply(state, question):
        return "Needs calculated."

    async def fake_coordinator(**options):
        handlers = options["tool_handlers"]
        await handlers["ask_water_supply_agent"]({"question": "Calculate needs"})
        await handlers["save_daily_report"]({"fields": [
            {"field_id": 1, "liters": 40000}, {"field_id": 2, "liters": 60000}
        ]})

    async def simulate():
        await init_db()
        assert await orchestrator_agent._saved_water_debt(18, {1, 2}, today_has_gap=True) == ({}, 1)
        async with get_db() as db:
            await db.execute("UPDATE farm SET container_current_level = 40000")
            await db.executemany("INSERT INTO fields (name, crop_type, area) VALUES (?, ?, ?)",
                                 [("Tomato", "tomato", 10000), ("Wheat", "wheat", 15000)])
            for day, unmet, calendar_date in [
                (1, 50000, None), (4, 2000, None), (12, 3000, None), (17, 9000, None),
                (17, 60000, None), (17, 10000, "2026-12-10"), (18, 40000, None), (19, 40000, None),
            ]:
                plan = {"fields": [{"field_id": 2, "needed_liters": 60000, "irrigate_liters": 60000 - unmet}]}
                await db.execute(
                    "INSERT INTO reports (day_number, summary, water_plan_json, calendar_date) VALUES (?, ?, ?, ?)",
                    (day, "saved", json.dumps(plan), calendar_date),
                )
            await db.commit()
        assert await orchestrator_agent._saved_water_debt(18, {1, 2}, today_has_gap=True) == (
            {1: 0, 2: 65000}, 2,
        )
        assert await orchestrator_agent._saved_water_debt(16, {1, 2}, today_has_gap=True) == (
            {1: 0, 2: 55000}, 1,
        )
        report = await orchestrator_agent.run_orchestrator_cycle(CycleState(18))
        assert json.loads(report["water_plan_json"])["fields"][1]["irrigate_liters"] > 0

        async def failed_history(*args):
            raise RuntimeError("history unavailable")

        monkeypatch.setattr(orchestrator_agent, "load_irrigation_history", failed_history)
        assert await orchestrator_agent._saved_water_debt(18, {1, 2}, today_has_gap=True) == ({}, 1)
        assert await orchestrator_agent._saved_water_debt(18, {1, 2}) == ({}, 0)

    monkeypatch.setattr(orchestrator_agent, "run_tool_agent", fake_coordinator)
    monkeypatch.setattr(orchestrator_agent, "run_water_supply_agent", fake_supply)
    asyncio.run(simulate())


def test_consecutive_coordinator_cycles_use_debt_from_their_saved_reports(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "consecutive-cycles.db"))

    async def fake_supply_model(**options):
        return "Tomato needs 40000 liters. Wheat needs 60000 liters."

    async def fake_coordinator_model(**options):
        handlers = options["tool_handlers"]
        await handlers["ask_water_supply_agent"]({"question": "Calculate needs"})
        await handlers["save_daily_report"]({
            "fields": [{"field_id": 1, "liters": 40000}, {"field_id": 2, "liters": 60000}],
        })
        return ""

    async def simulate():
        await init_db()
        async with get_db() as db:
            await db.execute(
                "UPDATE farm SET daily_water_supply = 40000, container_current_level = 40000"
            )
            await db.executemany(
                "INSERT INTO fields (name, crop_type, area) VALUES (?, ?, ?)",
                [("Tomato", "tomato", 10000), ("Wheat", "wheat", 15000)],
            )
            await db.commit()

        for day in (1, 2, 3):
            await orchestrator_agent.run_orchestrator_cycle(CycleState(day))

        async with get_db() as db:
            rows = await (await db.execute(
                "SELECT day_number, summary, water_plan_json FROM reports ORDER BY day_number"
            )).fetchall()
        assert [row["day_number"] for row in rows] == [1, 2, 3]
        assert "تنبيه:" not in rows[0]["summary"]
        assert rows[1]["summary"].endswith("تنبيه: المياه ناقصة يومين ورا بعض. فكّر في مصدر إضافي.")
        assert rows[2]["summary"].endswith(
            "تنبيه: المياه ناقصة 3 أيام ورا بعض. المصدر الحالي مش كفاية، محتاج مصدر مياه إضافي."
        )
        plans = [json.loads(row["water_plan_json"]) for row in rows]
        fields_by_day = [
            {field["field_id"]: field for field in plan["fields"]} for plan in plans
        ]
        first, second, third = fields_by_day
        assert first[1]["irrigate_liters"] == 40000
        assert first[2]["irrigate_liters"] == 0
        assert second[2]["irrigate_liters"] > 0
        assert second[1]["irrigate_liters"] < 40000
        for fields in (first, second):
            assert sum(field["irrigate_liters"] for field in fields.values()) <= 40000
        assert set(plans[1]) == {"fields", "available_liters"}
        for field in second.values():
            assert set(field) == {"field_id", "field", "needed_liters", "irrigate_liters", "pump_minutes", "review_day"}

        def deferred(fields):
            return {
                field_id for field_id, field in fields.items()
                if field["irrigate_liters"] == 0 and field["needed_liters"] > 0
            }

        assert deferred(first).isdisjoint(deferred(second))
        assert deferred(second).isdisjoint(deferred(third))

    monkeypatch.setattr(orchestrator_agent, "run_tool_agent", fake_coordinator_model)
    monkeypatch.setattr("app.agents.water_supply_agent.run_tool_agent", fake_supply_model)
    asyncio.run(simulate())
