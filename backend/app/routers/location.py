import asyncio
import json
import urllib.parse
import urllib.request
from urllib.error import URLError

from fastapi import APIRouter, HTTPException

router = APIRouter()

NOMINATIM_HEADERS = {"User-Agent": "OptimusAqua/1.0 (local-dev)"}


def _fetch_json(url: str) -> object:
    req = urllib.request.Request(url, headers=NOMINATIM_HEADERS)
    with urllib.request.urlopen(req, timeout=8) as res:
        return json.loads(res.read().decode("utf-8"))


async def _lookup(url: str) -> object:
    try:
        return await asyncio.to_thread(_fetch_json, url)
    except TimeoutError as exc:
        raise HTTPException(504, "خدمة المواقع اتأخرت. جرّب تاني أو اكتب الموقع يدويًا.") from exc
    except (URLError, ValueError) as exc:
        raise HTTPException(503, "خدمة المواقع غير متاحة حاليًا. جرّب تاني أو اكتب الموقع يدويًا.") from exc


@router.get("/search")
async def search_location(q: str) -> list[dict[str, str]]:
    query = q.strip()
    if not query:
        return []
    params = urllib.parse.urlencode(
        {"q": query, "format": "json", "limit": 5, "accept-language": "ar"}
    )
    url = f"https://nominatim.openstreetmap.org/search?{params}"
    data = await _lookup(url)
    return [
        {
            "display_name": item.get("display_name", ""),
            "lat": str(item.get("lat", "")),
            "lon": str(item.get("lon", "")),
        }
        for item in (data if isinstance(data, list) else [])
    ]


@router.get("/reverse")
async def reverse_location(lat: float, lon: float) -> dict[str, str]:
    params = urllib.parse.urlencode(
        {"lat": lat, "lon": lon, "format": "json", "accept-language": "ar"}
    )
    url = f"https://nominatim.openstreetmap.org/reverse?{params}"
    data = await _lookup(url)
    name = data.get("display_name", "") if isinstance(data, dict) else ""
    return {"display_name": name or f"{lat:.4f}, {lon:.4f}"}
