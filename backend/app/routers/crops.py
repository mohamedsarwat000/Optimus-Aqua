from fastapi import APIRouter

from app.data.fao_crops import FAO_CROPS, CropFAO

router = APIRouter()


@router.get("", response_model=list[CropFAO])
async def list_crops() -> list[CropFAO]:
    return list(FAO_CROPS.values())
