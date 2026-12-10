from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.routers import chat, crops, demo, farm, fields, location, reports, simulation


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await init_db()
    yield


app = FastAPI(title="Optimus Aqua API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(farm.router, prefix="/farm", tags=["farm"])
app.include_router(fields.router, prefix="/fields", tags=["fields"])
app.include_router(crops.router, prefix="/crops", tags=["crops"])
app.include_router(reports.router, prefix="/reports", tags=["reports"])
app.include_router(simulation.router, prefix="/simulation", tags=["simulation"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(location.router, prefix="/location", tags=["location"])
app.include_router(demo.router, prefix="/demo", tags=["demo"])


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


web_root = os.environ.get("FRONTEND_DIR")
if web_root:
    app.mount("/", StaticFiles(directory=Path(web_root), html=True), name="frontend")
