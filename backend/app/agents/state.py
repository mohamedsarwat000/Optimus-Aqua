import asyncio
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CycleState:
    """Temporary in-memory state alive only during a single simulation cycle."""

    day_number: int
    variable_data: dict[str, Any] | None = None
    saved_report: dict[str, Any] | None = None
    queue: asyncio.Queue[dict[str, Any] | None] = field(default_factory=asyncio.Queue)

    async def emit(self, from_agent: str, to_agent: str, message: str) -> None:
        await self.queue.put(
            {
                "type": "agent_message",
                "from_agent": from_agent,
                "to_agent": to_agent,
                "message": message,
            }
        )
