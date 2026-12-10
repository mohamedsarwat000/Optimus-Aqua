import asyncio
import json
from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, Response
from fastapi.responses import StreamingResponse
from openai import APIStatusError, OpenAIError
from pydantic import BaseModel

from app.agents.base import simulation_llm
from app.agents.orchestrator_agent import run_orchestrator_cycle
from app.agents.state import CycleState
from app.db import get_history_generation, reset_history
from app.models import SimulationRequest

router = APIRouter()


class ResetHistoryRequest(BaseModel):
    confirmed: Literal[True]


@router.post("/reset", status_code=204)
async def reset_simulation_history(payload: ResetHistoryRequest) -> Response:
    await reset_history()
    return Response(status_code=204)


@router.post("/run")
async def run_simulation(payload: SimulationRequest) -> StreamingResponse:
    state = CycleState(day_number=payload.day_number, history_generation=await get_history_generation())
    base_url = payload.llm_base_url.strip() if payload.llm_base_url else None
    model = payload.llm_model.strip() if payload.llm_model else None
    api_key = payload.llm_api_key.get_secret_value().strip() if payload.llm_api_key else None

    async def worker() -> None:
        try:
            async with simulation_llm(model, api_key, base_url=base_url):
                report = await run_orchestrator_cycle(state)
            await state.queue.put({"type": "report", "report": report})
        except APIStatusError as exc:
            await state.queue.put({"type": "error", "message": f"تعذر تشغيل النموذج ({exc.status_code})."})
        except OpenAIError:
            await state.queue.put({"type": "error", "message": "تعذر الاتصال بمزود نموذج اللغة."})
        except Exception as exc:
            message = str(exc)
            if api_key:
                message = message.replace(api_key, "[محجوب]")
            await state.queue.put({"type": "error", "message": message})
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
