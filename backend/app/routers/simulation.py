import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.agents.orchestrator_agent import run_orchestrator_cycle
from app.agents.state import CycleState
from app.models import SimulationRequest

router = APIRouter()


@router.post("/run")
async def run_simulation(payload: SimulationRequest) -> StreamingResponse:
    state = CycleState(day_number=payload.day_number)

    async def worker() -> None:
        try:
            report = await run_orchestrator_cycle(state)
            await state.queue.put({"type": "report", "report": report})
        except Exception as exc:
            await state.queue.put({"type": "error", "message": str(exc)})
        finally:
            await state.queue.put(None)

    async def event_stream() -> AsyncIterator[str]:
        task = asyncio.create_task(worker())
        try:
            while True:
                event = await state.queue.get()
                if event is None:
                    yield "data: {\"type\": \"done\"}\n\n"
                    break
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(event_stream(), media_type="text/event-stream")
