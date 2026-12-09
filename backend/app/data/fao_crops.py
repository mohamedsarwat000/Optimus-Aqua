from typing import TypedDict


class CropFAO(TypedDict):
    key: str
    name: str
    cycle_days: int
    daily_water_mm: float
    ideal_temp_c: str
    soil_moisture_note: str
    summary: str


FAO_CROPS: dict[str, CropFAO] = {
    "wheat": {
        "key": "wheat",
        "name": "القمح",
        "cycle_days": 120,
        "daily_water_mm": 4.5,
        "ideal_temp_c": "من 15 إلى 25 درجة مئوية",
        "soil_moisture_note": "حافظ على رطوبة التربة بشكل معتدل وتجنب تجمع المياه.",
        "summary": "يحتاج حوالي 4.5 ملم ماء يومياً (4.5 لتر لكل متر مربع). ينمو أفضل في الجو المعتدل (15–25 °م).",
    },
    "tomato": {
        "key": "tomato",
        "name": "الطماطم",
        "cycle_days": 90,
        "daily_water_mm": 6.0,
        "ideal_temp_c": "من 20 إلى 28 درجة مئوية",
        "soil_moisture_note": "يحتاج رطوبة يومية منتظمة ويجف سريعاً في الشمس الحارة.",
        "summary": "يحتاج حوالي 6.0 ملم ماء يومياً (6.0 لتر لكل متر مربع). يفضل الجو الدافئ (20–28 °م).",
    },
    "corn": {
        "key": "corn",
        "name": "الذرة",
        "cycle_days": 100,
        "daily_water_mm": 5.5,
        "ideal_temp_c": "من 18 إلى 30 درجة مئوية",
        "soil_moisture_note": "يحتاج رياً منتظماً خاصة في الأيام الحارة أو ذات الرياح.",
        "summary": "يحتاج حوالي 5.5 ملم ماء يومياً (5.5 لتر لكل متر مربع). ينمو جيداً في الجو الدافئ (18–30 °م).",
    },
    "potato": {
        "key": "potato",
        "name": "البطاطس",
        "cycle_days": 110,
        "daily_water_mm": 5.0,
        "ideal_temp_c": "من 15 إلى 22 درجة مئوية",
        "soil_moisture_note": "يفضل تربة رطبة بانتظام وباردة نسبياً دون إغراق.",
        "summary": "يحتاج حوالي 5.0 ملم ماء يومياً (5.0 لتر لكل متر مربع). ينمو أفضل في الجو المائل للبرودة (15–22 °م).",
    },
    "olive": {
        "key": "olive",
        "name": "الزيتون",
        "cycle_days": 180,
        "daily_water_mm": 2.5,
        "ideal_temp_c": "من 18 إلى 32 درجة مئوية",
        "soil_moisture_note": "يتحمل الجفاف؛ يكفيه ري خفيف مع تصريف جيد للتربة.",
        "summary": "يحتاج حوالي 2.5 ملم ماء يومياً (2.5 لتر لكل متر مربع). يتحمل الحرارة جيداً (18–32 °م).",
    },
}


def get_crop_fao(crop_key: str) -> CropFAO | None:
    return FAO_CROPS.get(crop_key.lower())
