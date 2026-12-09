from typing import Literal

from pydantic import BaseModel, SecretStr

WaterSourceType = Literal["container", "pump"]
RefillPeriod = Literal["day", "week", "month"]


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


class FieldCreate(BaseModel):
    name: str
    crop_type: str
    area: float
    specs: str = ""


class Field(FieldCreate):
    id: int


class Report(BaseModel):
    id: int
    day_number: int
    summary: str
    water_plan_json: str = "{}"
    has_gap: bool = False
    created_at: str


class SimulationRequest(BaseModel):
    day_number: int
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_api_key: SecretStr | None = None


class ChatRequest(BaseModel):
    message: str
    day_number: int | None = None
