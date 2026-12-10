import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.agents import orchestrator_agent
from app.config import settings
from app.db import reset_history
from app.main import app
from app.models import Farm


def test_reset_clears_reports_and_chat_and_allows_a_fresh_day_one(tmp_path, monkeypatch):
    database = tmp_path / "farm.db"
    monkeypatch.setattr(settings, "database_path", str(database))

    async def water_analysis(*args):
        return "Wheat needs 500 liters."

    async def coordinator(**options):
        tools = options["tool_handlers"]
        assert (await tools["get_farmer_notes"]({}))["items"] == []
        assert (await tools["get_report_archive"]({}))["items"] == []
        await tools["ask_water_supply_agent"]({"question": "Calculate demand"})
        await tools["save_daily_report"]({"fields": [{"field_id": 1, "liters": 500}]})
        return ""

    monkeypatch.setattr(orchestrator_agent, "run_water_supply_agent", water_analysis)
    monkeypatch.setattr(orchestrator_agent, "run_tool_agent", coordinator)

    with TestClient(app) as client:
        with sqlite3.connect(database) as db:
            db.execute("UPDATE farm SET name = 'Test farm', container_current_level = 500")
            db.execute("INSERT INTO fields (name, crop_type, area) VALUES ('Wheat', 'wheat', 100)")
            db.execute("INSERT INTO reports (day_number, summary) VALUES (1, 'Old simulation')")
            db.execute("INSERT INTO reports (day_number, calendar_date, summary) VALUES (1, '2026-12-10', 'Chat report')")
            db.execute("INSERT INTO farmer_chat_notes (calendar_date, message) VALUES ('2026-12-10', 'Old note')")
        farm = client.get("/farm").json()
        fields = client.get("/fields").json()

        assert client.post("/simulation/reset", json={"confirmed": False}).status_code == 422
        assert len(client.get("/reports").json()) == 2
        assert client.post("/simulation/reset", json={"confirmed": True}).status_code == 204
        assert client.get("/reports").json() == []
        assert client.get("/farm").json() == farm
        assert client.get("/fields").json() == fields
        with sqlite3.connect(database) as db:
            assert db.execute("SELECT COUNT(*) FROM farmer_chat_notes").fetchone()[0] == 0

        result = client.post("/simulation/run", json={"day_number": 1})
        events = [json.loads(line[6:]) for line in result.text.splitlines() if line.startswith("data: ")]
        assert [event["type"] for event in events][-2:] == ["report", "done"]
        reports = client.get("/reports").json()
        assert len(reports) == 1 and reports[0]["day_number"] == 1
        assert json.loads(reports[0]["water_plan_json"])["fields"][0]["irrigate_liters"] == 500


def test_farm_reset_restores_defaults_and_removes_all_farm_data(tmp_path, monkeypatch):
    database = tmp_path / "farm.db"
    monkeypatch.setattr(settings, "database_path", str(database))
    farm = Farm(
        name="Minya",
        location="Egypt",
        total_area=100,
        soil_type="sandy",
        specs="Old farm notes",
        water_source_type="pump",
        daily_water_supply=5000,
        container_current_level=1000,
        container_refill_period="month",
        irrigation_method="drip",
        pump_available_hours=8,
    ).model_dump(mode="json")
    field = {"name": "Wheat", "crop_type": "wheat", "area": 100,
             "specs": "Old field notes", "planting_date": "2026-12-10"}

    with TestClient(app) as client:
        assert client.put("/farm", json=farm).status_code == 200
        assert client.post("/fields", json=field).status_code == 200
        with sqlite3.connect(database) as db:
            db.execute("INSERT INTO reports (day_number, summary) VALUES (1, 'Old report')")
            db.execute("INSERT INTO farmer_chat_notes (calendar_date, message) VALUES ('2026-12-10', 'Old note')")

        assert client.post("/farm/reset", json={"confirmed": False}).status_code == 422
        assert client.get("/farm").json() == farm
        assert len(client.get("/fields").json()) == 1
        assert len(client.get("/reports").json()) == 1

        for _ in range(2):
            assert client.post("/farm/reset", json={"confirmed": True}).status_code == 204
            assert client.get("/farm").json() == Farm().model_dump(mode="json")
            assert client.get("/fields").json() == []
            assert client.get("/reports").json() == []
        with sqlite3.connect(database) as db:
            assert db.execute("SELECT COUNT(*) FROM farmer_chat_notes").fetchone()[0] == 0

        assert client.put("/farm", json={"name": "New farm"}).json()["name"] == "New farm"
        assert client.post("/fields", json=field).status_code == 200


@pytest.mark.parametrize("include_farm", [False, True])
def test_in_flight_simulation_and_chat_cannot_restore_reset_history(tmp_path, monkeypatch, include_farm):
    database = tmp_path / "farm.db"
    monkeypatch.setattr(settings, "database_path", str(database))

    async def reset_before_model_saves(**options):
        tools = options["tool_handlers"]
        await reset_history(include_farm=include_farm)
        if "save_daily_report" in tools:
            await tools["save_daily_report"]({"fields": [{"field_id": 1, "liters": 500}]})
        else:
            await tools["save_custom_report"]({"summary": "Stale chat report"})
        return ""

    async def water_analysis(*args):
        return "Wheat needs 500 liters."

    # Reset after analysis so the simulated save reaches the real report writer.
    async def coordinator(**options):
        if "ask_water_supply_agent" in options["tool_handlers"]:
            await options["tool_handlers"]["ask_water_supply_agent"]({"question": "Calculate demand"})
        return await reset_before_model_saves(**options)

    monkeypatch.setattr(orchestrator_agent, "run_tool_agent", coordinator)
    monkeypatch.setattr(orchestrator_agent, "run_water_supply_agent", water_analysis)

    with TestClient(app) as client:
        with sqlite3.connect(database) as db:
            db.execute("INSERT INTO fields (name, crop_type, area) VALUES ('Wheat', 'wheat', 100)")
        simulation = client.post("/simulation/run", json={"day_number": 1})
        events = [json.loads(line[6:]) for line in simulation.text.splitlines() if line.startswith("data: ")]
        assert [event["type"] for event in events][-2:] == ["error", "done"]
        assert client.post("/chat", json={"message": "Save a report"}).status_code == 409
        assert client.get("/reports").json() == []
        with sqlite3.connect(database) as db:
            assert db.execute("SELECT COUNT(*) FROM farmer_chat_notes").fetchone()[0] == 0
