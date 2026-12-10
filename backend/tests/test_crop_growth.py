import json

from fastapi.testclient import TestClient

from app.agents import orchestrator_agent, water_supply_agent
from app.agents.farm_field_agent import simulation_field_growth
from app.config import settings
from app.main import app


def test_growth_uses_each_planting_date_and_does_not_guess_missing_stages():
    fields = [
        {"id": 1, "crop_type": "wheat", "planting_date": "2026-01-01"},
        {"id": 2, "crop_type": "potato", "planting_date": "2026-01-31"},
        {"id": 3, "crop_type": "wheat", "planting_date": None},
        {"id": 4, "crop_type": "olive", "planting_date": "2026-01-01"},
    ]
    result = simulation_field_growth(fields, 31)
    assert result["simulation_date"] == "2026-01-31"
    assert result["field_growth"] == {
        1: {"crop_age_days": 30, "estimated_growth_stage": "تطور النمو"},
        2: {"crop_age_days": 0, "estimated_growth_stage": "بداية النمو"},
        3: {"crop_age_days": None, "estimated_growth_stage": None},
        4: {"crop_age_days": 30, "estimated_growth_stage": None},
    }


def test_irrigation_reads_growth_farm_notes_and_image_observation(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "growth.db"))

    async def coordinator(**options):
        handlers = options["tool_handlers"]
        if "save_image_observation" in handlers:
            chat_context = json.loads(options["user_prompt"][0]["text"].split("بيانات المزرعة والأرشيف:\n", 1)[1])
            assert chat_context["المزرعة"]["area_unit"] == "m2"
            assert all(field["area_unit"] == "m2" and field["irrigation_method"] == "drip"
                       for field in chat_context["الحقول"])
            await handlers["save_image_observation"]({"observation": "Wheat leaves appear droopy."})
        else:
            await handlers["ask_water_supply_agent"]({"question": "Estimate demand"})
            await handlers["save_daily_report"]({
                "fields": [{"field_id": 1, "liters": 550}, {"field_id": 2, "liters": 700}],
            })
        return "OK"

    async def water_model(**options):
        context = json.loads(options["user_prompt"].split("بيانات المحاكاة:\n", 1)[1])
        assert context["simulation_date"] == "2026-01-30"
        assert context["fields"][0]["crop_age_days"] == 29
        assert context["fields"][1]["estimated_growth_stage"] == "قبل الزراعة"
        assert context["farm"]["specs"] == "Farm note"
        assert context["fields"][0]["specs"] == "Field note"
        assert all(field["area_unit"] == "m2" and field["irrigation_method"] == "drip"
                   for field in context["fields"])
        assert "soil_moisture_pct" in context["environment"]
        notes = [note["message"] for note in context["farmer_reported_notes"]["items"]]
        assert "Wheat photo from simulation day 29." in notes
        assert any("Wheat leaves appear droopy." in note for note in notes)
        return "Wheat needs 550 liters."

    monkeypatch.setattr(orchestrator_agent, "run_tool_agent", coordinator)
    monkeypatch.setattr(water_supply_agent, "run_tool_agent", water_model)
    wheat = {"name": "Wheat", "crop_type": "wheat", "area": 100, "specs": "Field note"}

    with TestClient(app) as client:
        assert client.put("/farm", json={
            "specs": "Farm note", "container_current_level": 2000, "irrigation_method": "drip",
        }).status_code == 200
        assert client.post("/fields", json=wheat | {"planting_date": "2026-01-01"}).status_code == 200
        assert client.post("/fields", json={"name": "Potato", "crop_type": "potato", "area": 100,
                                            "planting_date": "2026-02-02"}).status_code == 200
        assert client.put("/fields/1", json=wheat).json()["planting_date"] == "2026-01-01"
        chat = client.post("/chat", json={
            "message": "Wheat photo from simulation day 29.", "day_number": 29,
            "image": "data:image/png;base64,iVBORw0KGgo=",
        })
        assert chat.status_code == 200

        response = client.post("/simulation/run", json={"day_number": 30})
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
        report = next(event["report"] for event in events if event["type"] == "report")
        plan = json.loads(report["water_plan_json"])["fields"]
        assert [item["irrigate_liters"] for item in plan] == [550, 0]
        assert plan[1]["review_day"] == 33
        assert client.put("/fields/1", json=wheat | {"planting_date": None}).json()["planting_date"] is None
