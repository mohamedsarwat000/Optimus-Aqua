from typing import Any

# بيانات محاكاة ثابتة لدورة المحصول (30 يوماً): الطقس والهواء والتربة.
DAILY_SIMULATION_DATA: list[dict[str, Any]] = [
    {"day": 1, "temp_c": 24, "humidity_pct": 52, "wind_kmh": 12, "sun_hours": 9.5, "air_oxygen_pct": 20.9, "soil_moisture_pct": 42, "soil_temp_c": 20, "rainfall_mm": 0.0, "condition": "صافٍ ومعتدل"},
    {"day": 2, "temp_c": 26, "humidity_pct": 48, "wind_kmh": 14, "sun_hours": 10.0, "air_oxygen_pct": 20.9, "soil_moisture_pct": 39, "soil_temp_c": 21, "rainfall_mm": 0.0, "condition": "مشمس ودافئ"},
    {"day": 3, "temp_c": 29, "humidity_pct": 40, "wind_kmh": 18, "sun_hours": 11.0, "air_oxygen_pct": 20.8, "soil_moisture_pct": 33, "soil_temp_c": 23, "rainfall_mm": 0.0, "condition": "حار مع نسيم نشط"},
    {"day": 4, "temp_c": 32, "humidity_pct": 34, "wind_kmh": 20, "sun_hours": 11.5, "air_oxygen_pct": 20.8, "soil_moisture_pct": 28, "soil_temp_c": 25, "rainfall_mm": 0.0, "condition": "حار وجاف"},
    {"day": 5, "temp_c": 27, "humidity_pct": 55, "wind_kmh": 10, "sun_hours": 7.5, "air_oxygen_pct": 20.9, "soil_moisture_pct": 36, "soil_temp_c": 22, "rainfall_mm": 2.0, "condition": "غائم جزئياً مع رذاذ خفيف"},
    {"day": 6, "temp_c": 22, "humidity_pct": 68, "wind_kmh": 15, "sun_hours": 5.0, "air_oxygen_pct": 21.0, "soil_moisture_pct": 52, "soil_temp_c": 19, "rainfall_mm": 6.5, "condition": "غائم مع أمطار"},
    {"day": 7, "temp_c": 23, "humidity_pct": 60, "wind_kmh": 11, "sun_hours": 8.0, "air_oxygen_pct": 20.9, "soil_moisture_pct": 48, "soil_temp_c": 19, "rainfall_mm": 0.0, "condition": "لطيف وصافٍ"},
    {"day": 8, "temp_c": 25, "humidity_pct": 50, "wind_kmh": 13, "sun_hours": 9.5, "air_oxygen_pct": 20.9, "soil_moisture_pct": 43, "soil_temp_c": 20, "rainfall_mm": 0.0, "condition": "مشمس"},
    {"day": 9, "temp_c": 28, "humidity_pct": 44, "wind_kmh": 16, "sun_hours": 10.5, "air_oxygen_pct": 20.9, "soil_moisture_pct": 37, "soil_temp_c": 22, "rainfall_mm": 0.0, "condition": "دافئ ومشمس"},
    {"day": 10, "temp_c": 31, "humidity_pct": 36, "wind_kmh": 19, "sun_hours": 11.2, "air_oxygen_pct": 20.8, "soil_moisture_pct": 30, "soil_temp_c": 24, "rainfall_mm": 0.0, "condition": "حار وعاصف"},
    {"day": 11, "temp_c": 34, "humidity_pct": 28, "wind_kmh": 22, "sun_hours": 12.0, "air_oxygen_pct": 20.7, "soil_moisture_pct": 24, "soil_temp_c": 27, "rainfall_mm": 0.0, "condition": "موجة حر وجفاف شديد"},
    {"day": 12, "temp_c": 33, "humidity_pct": 30, "wind_kmh": 18, "sun_hours": 11.8, "air_oxygen_pct": 20.8, "soil_moisture_pct": 25, "soil_temp_c": 26, "rainfall_mm": 0.0, "condition": "شديد الحرارة"},
    {"day": 13, "temp_c": 29, "humidity_pct": 42, "wind_kmh": 14, "sun_hours": 10.0, "air_oxygen_pct": 20.9, "soil_moisture_pct": 31, "soil_temp_c": 23, "rainfall_mm": 0.0, "condition": "دافئ"},
    {"day": 14, "temp_c": 25, "humidity_pct": 58, "wind_kmh": 12, "sun_hours": 8.0, "air_oxygen_pct": 20.9, "soil_moisture_pct": 40, "soil_temp_c": 21, "rainfall_mm": 1.5, "condition": "معتدل مع زخات خفيفة"},
    {"day": 15, "temp_c": 24, "humidity_pct": 62, "wind_kmh": 9, "sun_hours": 7.5, "air_oxygen_pct": 21.0, "soil_moisture_pct": 45, "soil_temp_c": 20, "rainfall_mm": 0.0, "condition": "هادئ ولطيف"},
    {"day": 16, "temp_c": 26, "humidity_pct": 50, "wind_kmh": 11, "sun_hours": 9.8, "air_oxygen_pct": 20.9, "soil_moisture_pct": 40, "soil_temp_c": 21, "rainfall_mm": 0.0, "condition": "مشمس"},
    {"day": 17, "temp_c": 28, "humidity_pct": 45, "wind_kmh": 15, "sun_hours": 10.4, "air_oxygen_pct": 20.9, "soil_moisture_pct": 35, "soil_temp_c": 22, "rainfall_mm": 0.0, "condition": "دافئ مع نسيم"},
    {"day": 18, "temp_c": 30, "humidity_pct": 38, "wind_kmh": 17, "sun_hours": 11.0, "air_oxygen_pct": 20.8, "soil_moisture_pct": 30, "soil_temp_c": 24, "rainfall_mm": 0.0, "condition": "حار"},
    {"day": 19, "temp_c": 27, "humidity_pct": 52, "wind_kmh": 13, "sun_hours": 8.5, "air_oxygen_pct": 20.9, "soil_moisture_pct": 36, "soil_temp_c": 22, "rainfall_mm": 0.0, "condition": "مشمس جزئياً"},
    {"day": 20, "temp_c": 21, "humidity_pct": 74, "wind_kmh": 16, "sun_hours": 4.0, "air_oxygen_pct": 21.0, "soil_moisture_pct": 58, "soil_temp_c": 18, "rainfall_mm": 9.0, "condition": "يوم ممطر"},
    {"day": 21, "temp_c": 22, "humidity_pct": 66, "wind_kmh": 10, "sun_hours": 7.0, "air_oxygen_pct": 21.0, "soil_moisture_pct": 54, "soil_temp_c": 18, "rainfall_mm": 0.0, "condition": "بارد ورطب"},
    {"day": 22, "temp_c": 25, "humidity_pct": 54, "wind_kmh": 11, "sun_hours": 9.2, "air_oxygen_pct": 20.9, "soil_moisture_pct": 47, "soil_temp_c": 20, "rainfall_mm": 0.0, "condition": "صافٍ"},
    {"day": 23, "temp_c": 27, "humidity_pct": 47, "wind_kmh": 13, "sun_hours": 10.1, "air_oxygen_pct": 20.9, "soil_moisture_pct": 41, "soil_temp_c": 21, "rainfall_mm": 0.0, "condition": "دافئ"},
    {"day": 24, "temp_c": 30, "humidity_pct": 39, "wind_kmh": 16, "sun_hours": 11.0, "air_oxygen_pct": 20.8, "soil_moisture_pct": 34, "soil_temp_c": 23, "rainfall_mm": 0.0, "condition": "حار ومشمس"},
    {"day": 25, "temp_c": 33, "humidity_pct": 31, "wind_kmh": 21, "sun_hours": 11.6, "air_oxygen_pct": 20.8, "soil_moisture_pct": 27, "soil_temp_c": 26, "rainfall_mm": 0.0, "condition": "حار مع رياح جافة"},
    {"day": 26, "temp_c": 31, "humidity_pct": 35, "wind_kmh": 17, "sun_hours": 11.0, "air_oxygen_pct": 20.8, "soil_moisture_pct": 29, "soil_temp_c": 25, "rainfall_mm": 0.0, "condition": "حار"},
    {"day": 27, "temp_c": 28, "humidity_pct": 46, "wind_kmh": 12, "sun_hours": 9.8, "air_oxygen_pct": 20.9, "soil_moisture_pct": 35, "soil_temp_c": 22, "rainfall_mm": 0.0, "condition": "دافئ وهادئ"},
    {"day": 28, "temp_c": 26, "humidity_pct": 53, "wind_kmh": 10, "sun_hours": 9.0, "air_oxygen_pct": 20.9, "soil_moisture_pct": 40, "soil_temp_c": 21, "rainfall_mm": 0.0, "condition": "معتدل"},
    {"day": 29, "temp_c": 24, "humidity_pct": 60, "wind_kmh": 12, "sun_hours": 7.5, "air_oxygen_pct": 20.9, "soil_moisture_pct": 44, "soil_temp_c": 20, "rainfall_mm": 1.0, "condition": "غيوم خفيفة"},
    {"day": 30, "temp_c": 25, "humidity_pct": 55, "wind_kmh": 11, "sun_hours": 9.0, "air_oxygen_pct": 20.9, "soil_moisture_pct": 42, "soil_temp_c": 20, "rainfall_mm": 0.0, "condition": "صافٍ - نهاية الدورة"},
]


def get_simulated_day_data(day_number: int) -> dict[str, Any]:
    index = (max(1, day_number) - 1) % len(DAILY_SIMULATION_DATA)
    data = dict(DAILY_SIMULATION_DATA[index])
    data["day"] = day_number
    return data
