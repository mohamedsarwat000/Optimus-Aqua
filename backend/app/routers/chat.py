import base64
import binascii

from fastapi import APIRouter, HTTPException

from app.agents.orchestrator_agent import chat_with_orchestrator_agent
from app.db import HistoryResetError
from app.models import ChatRequest

router = APIRouter()


@router.post("")
async def chat_with_orchestrator(payload: ChatRequest) -> dict[str, str]:
    if payload.image:
        mime, separator, encoded = payload.image.partition(";base64,")
        signatures = {
            "data:image/jpeg": b"\xff\xd8\xff",
            "data:image/png": b"\x89PNG\r\n\x1a\n",
            "data:image/webp": b"RIFF",
        }
        try:
            image = base64.b64decode(encoded, validate=True) if separator else b""
        except (ValueError, binascii.Error):
            image = b""
        if (
            mime not in signatures or not image.startswith(signatures[mime])
            or len(image) > 5 * 1024 * 1024
            or (mime == "data:image/webp" and image[8:12] != b"WEBP")
        ):
            raise HTTPException(422, "أرفق صورة صالحة بحجم لا يزيد عن خمسة ميغابايت")
    try:
        reply = await chat_with_orchestrator_agent(
            payload.message, payload.day_number, image=payload.image,
            history=[turn.model_dump() for turn in payload.history],
        )
    except HistoryResetError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"reply": reply}
