from datetime import date
from typing import Literal

from pydantic import BaseModel, SecretStr
from pydantic import Field as PydanticField

WaterSourceType = Literal["container", "pump"]
RefillPeriod = Literal["day", "week", "month"]
IrrigationMethod = Literal["drip", "sprinkler", "surface"]


class Farm(BaseModel):
    name: str = "مزرعتي"
    location: str = ""
    total_area: float = 0
    soil_type: str = ""
    specs: str = ""
    water_source_type: WaterSourceType = "container"
    daily_water_supply: float = 0
    container_current_level: float = 0
    container_refill_period: RefillPeriod = "day"
    irrigation_method: IrrigationMethod | None = None
    pump_available_hours: float | None = PydanticField(default=None, ge=0, le=24)


class FieldCreate(BaseModel):
    name: str
    crop_type: str
    area: float
    specs: str = ""
    planting_date: date | None = None


class Field(FieldCreate):
    id: int


class Report(BaseModel):
    id: int
    day_number: int
    summary: str
    water_plan_json: str = "{}"
    has_gap: bool = False
    created_at: str
    calendar_date: str | None = None
    next_day_instruction: str = ""


class SimulationRequest(BaseModel):
    day_number: int
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_api_key: SecretStr | None = None


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = PydanticField(max_length=12000)


class ChatRequest(BaseModel):
    message: str = PydanticField(max_length=12000)
    day_number: int | None = None
    image: str | None = PydanticField(default=None, max_length=7_000_000)
    history: list[ChatTurn] = PydanticField(default_factory=list, max_length=10)
