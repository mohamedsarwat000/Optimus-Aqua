import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
from dataclasses import dataclass, field
from typing import Any


def current_farm_date():
    return datetime.now(ZoneInfo("Africa/Cairo")).date()


@dataclass
class CycleState:
    """Temporary in-memory state alive only during a single simulation cycle."""

    day_number: int
    variable_data: dict[str, Any] | None = None
    saved_report: dict[str, Any] | None = None
    queue: asyncio.Queue[dict[str, Any] | None] = field(default_factory=asyncio.Queue)
    history_generation: int | None = None

    @property
    def day_context(self) -> str:
        return f"أنت تعمل على يوم المحاكاة رقم {self.day_number} وليس يوم التقويم"

    async def emit(self, from_agent: str, to_agent: str, message: str) -> None:
        await self.queue.put(
            {
                "type": "agent_message",
                "from_agent": from_agent,
                "to_agent": to_agent,
                "message": message,
            }
        )
