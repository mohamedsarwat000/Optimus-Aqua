from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import aiosqlite

from app.config import settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS farm (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL DEFAULT 'مزرعتي',
    location TEXT NOT NULL DEFAULT '',
    total_area REAL NOT NULL DEFAULT 0,
    soil_type TEXT NOT NULL DEFAULT '',
    specs TEXT NOT NULL DEFAULT '',
    water_source_type TEXT NOT NULL DEFAULT 'container' CHECK (water_source_type IN ('container', 'pump')),
    daily_water_supply REAL NOT NULL DEFAULT 0,
    container_current_level REAL NOT NULL DEFAULT 0,
    container_refill_period TEXT NOT NULL DEFAULT 'day' CHECK (container_refill_period IN ('day', 'week', 'month')),
    irrigation_method TEXT,
    pump_available_hours REAL
);

CREATE TABLE IF NOT EXISTS fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    crop_type TEXT NOT NULL,
    area REAL NOT NULL,
    specs TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day_number INTEGER NOT NULL,
    summary TEXT NOT NULL,
    water_plan_json TEXT NOT NULL DEFAULT '{}',
    has_gap INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS farmer_chat_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    calendar_date TEXT NOT NULL,
    simulation_day INTEGER,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


async def init_db() -> None:
    async with aiosqlite.connect(settings.database_path) as db:
        await db.executescript(SCHEMA_SQL)
        # ترقية آمنة لقاعدة البيانات الحالية إن لم تكن الأعمدة الجديدة موجودة
        cols = {row[1] for row in await (await db.execute("PRAGMA table_info(farm)")).fetchall()}
        if "container_current_level" not in cols:
            await db.execute("ALTER TABLE farm ADD COLUMN container_current_level REAL NOT NULL DEFAULT 0")
        if "container_refill_period" not in cols:
            await db.execute("ALTER TABLE farm ADD COLUMN container_refill_period TEXT NOT NULL DEFAULT 'day'")
        if "soil_type" not in cols:
            await db.execute("ALTER TABLE farm ADD COLUMN soil_type TEXT NOT NULL DEFAULT ''")
        if "irrigation_method" not in cols:
            await db.execute("ALTER TABLE farm ADD COLUMN irrigation_method TEXT")
        if "pump_available_hours" not in cols:
            await db.execute("ALTER TABLE farm ADD COLUMN pump_available_hours REAL")
        report_cols = {row[1] for row in await (await db.execute("PRAGMA table_info(reports)")).fetchall()}
        if "calendar_date" not in report_cols:
            await db.execute("ALTER TABLE reports ADD COLUMN calendar_date TEXT")
        if "next_day_instruction" not in report_cols:
            await db.execute("ALTER TABLE reports ADD COLUMN next_day_instruction TEXT NOT NULL DEFAULT ''")
        await db.execute("INSERT OR IGNORE INTO farm (id) VALUES (1)")
        await db.commit()


@asynccontextmanager
async def get_db() -> AsyncIterator[aiosqlite.Connection]:
    async with aiosqlite.connect(settings.database_path) as db:
        db.row_factory = aiosqlite.Row
        yield db
