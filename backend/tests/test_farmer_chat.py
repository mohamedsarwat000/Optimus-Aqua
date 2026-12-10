import unittest
from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.agents import orchestrator_agent as agent
from app.config import settings
from app.db import init_db
from app.models import ChatRequest
from app.routers.chat import chat_with_orchestrator
from app.routers.reports import list_reports


class FarmerChatTests(unittest.IsolatedAsyncioTestCase):
    async def test_image_report_and_next_day_memory_across_years(self):
        image = "data:image/png;base64,iVBORw0KGgo="

        async def model(**options):
            self.assertIn("31 12 2026", options["day_context"])
            self.assertEqual(options["user_prompt"][1]["image_url"]["url"], image)
            await options["tool_handlers"]["save_custom_report"]({
                "summary": "تقرير المزارع",
                "next_day_instruction": "راجع الري",
            })
            return "تم حفظ التقرير"

        with (
            TemporaryDirectory() as directory,
            patch.object(settings, "database_path", directory + "/farm.db"),
            patch.object(agent, "current_farm_date", return_value=date(2026, 12, 31)),
        ):
            await init_db()
            with patch.object(agent, "run_tool_agent", side_effect=model):
                reply = await chat_with_orchestrator(ChatRequest(message="احفظ", image=image))
            self.assertEqual(reply["reply"], "تم حفظ التقرير")
            self.assertEqual((await list_reports())[0].calendar_date, "2026-12-31")
            self.assertEqual(await agent.instructions_for_date(date(2027, 1, 1)), ["راجع الري"])
            self.assertEqual(await agent.instructions_for_date(date(2026, 12, 31)), [])
            self.assertEqual(await list_reports(day_number=31), [])
