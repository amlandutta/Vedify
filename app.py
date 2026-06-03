from datetime import date, datetime, timedelta
import os
from pathlib import Path
import shutil
import sys
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent

RUNTIME_DATA_DIR = BASE_DIR / ".runtime_data"
SKYFIELD_SOURCE_DIR = BASE_DIR / "skyfield_data"
if SKYFIELD_SOURCE_DIR.exists():
    target_dir = RUNTIME_DATA_DIR / "jyotishganit"
    target_dir.mkdir(parents=True, exist_ok=True)
    for filename in ("de421.bsp", "hip_main.dat"):
        source = SKYFIELD_SOURCE_DIR / filename
        target = target_dir / filename
        if source.exists() and not target.exists():
            shutil.copyfile(source, target)
    os.environ.setdefault("XDG_DATA_HOME", str(RUNTIME_DATA_DIR))
    os.environ.setdefault("LOCALAPPDATA", str(RUNTIME_DATA_DIR))

from jyotishganit import calculate_birth_chart, get_birth_chart_json

STATIC_DIR = BASE_DIR / "static"
DASHA_WINDOW_START = date.today().replace(year=date.today().year - 20)
DASHA_WINDOW_END = date.today().replace(year=date.today().year + 10)
DIVISIONAL_NAMES = {
    "d2": "Hora",
    "d3": "Drekkana",
    "d4": "Chaturthamsha / Turyamsha",
    "d7": "Saptamsha",
    "d9": "Navamsha",
    "d10": "Dashamsha",
    "d12": "Dwadashamsha",
    "d16": "Shodashamsha / Kalamsha",
    "d20": "Vimshamsha",
    "d24": "Chaturvimshamsha / Siddhamsha",
    "d27": "Saptavimshamsha / Bhamsha",
    "d30": "Trimshamsha",
    "d40": "Khavedamsha",
    "d45": "Akshavedamsha",
    "d60": "Shashtiamsha",
}
DIVISIONAL_ORDER = list(DIVISIONAL_NAMES.keys())
DRISHTI_RULES = {
    "Sun": {"first": [3, 10], "second": [9, 5], "third": [8, 4], "full": [7]},
    "Moon": {"first": [3, 10], "second": [9, 5], "third": [8, 4], "full": [7]},
    "Mars": {"first": [3, 10], "second": [9, 5], "third": [], "full": [4, 7, 8]},
    "Mercury": {"first": [3, 10], "second": [9, 5], "third": [8, 4], "full": [7]},
    "Jupiter": {"first": [3, 10], "second": [], "third": [8, 4], "full": [5, 7, 9]},
    "Venus": {"first": [], "second": [9, 5], "third": [8, 4], "full": [7]},
    "Saturn": {"first": [], "second": [9, 5], "third": [8, 4], "full": [3, 7, 10]},
    "Rahu": {"first": [3, 6], "second": [2, 10], "third": [], "full": [5, 7, 9]},
    "Ketu": {"first": [3, 6], "second": [2, 10], "third": [], "full": [5, 7, 9]},
}
ZODIAC_SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]
SIGN_LORDS = {
    "Aries": "Mars",
    "Taurus": "Venus",
    "Gemini": "Mercury",
    "Cancer": "Moon",
    "Leo": "Sun",
    "Virgo": "Mercury",
    "Libra": "Venus",
    "Scorpio": "Mars",
    "Sagittarius": "Jupiter",
    "Capricorn": "Saturn",
    "Aquarius": "Saturn",
    "Pisces": "Jupiter",
}

app = FastAPI(title="Vedify")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChartRequest(BaseModel):
    name: str | None = None
    date: str = Field(..., examples=["1996-07-04"])
    time: str = Field(..., examples=["09:10"])
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    utc_offset: float = Field(..., ge=-14, le=14)


def _round(value: Any, places: int = 4) -> Any:
    try:
        return float(round(value, places))
    except TypeError:
        return value


def _parse_birth_datetime(date_text: str, time_text: str) -> datetime:
    if len(time_text.split(":")) == 2:
        time_text = f"{time_text}:00"
    return datetime.fromisoformat(f"{date_text}T{time_text}")


def _date_from_text(value: str) -> date | None:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def _period_overlaps(start_text: str, end_text: str) -> bool:
    start = _date_from_text(start_text)
    end = _date_from_text(end_text)
    if not start or not end:
        return False
    return start <= DASHA_WINDOW_END and end >= DASHA_WINDOW_START


def _is_current(start_text: str, end_text: str) -> str:
    today = date.today()
    start = _date_from_text(start_text)
    end = _date_from_text(end_text)
    return "Current" if start and end and start <= today <= end else ""


def _planet_rows(chart: Any) -> list[dict[str, Any]]:
    rows = []
    for planet in chart.d1_chart.planets:
        shadbala = planet.shadbala.get("Shadbala", {}) if planet.shadbala else {}
        placement_house = f"{planet.house} (Ascendant)" if planet.house == 1 else str(planet.house)
        rows.append(
            {
                "planet": planet.celestial_body,
                "sign": planet.sign,
                "degrees": _round(planet.sign_degrees),
                "nakshatra": planet.nakshatra,
                "pada": planet.pada,
                "lordship": ", ".join(str(h) for h in planet.has_lordship_houses) or "-",
                "placementHouse": placement_house,
                "motion": planet.motion_type,
                "dignity": getattr(planet.dignities, "dignity", ""),
                "shadbalaTotal": _round(shadbala.get("Total")),
                "shadbalaRupas": _round(shadbala.get("Rupas")),
            }
        )
    return rows


def _house_rows(chart: Any) -> list[dict[str, Any]]:
    rows = []
    ranked = sorted(chart.d1_chart.houses, key=lambda h: h.bhava_bala, reverse=True)
    ranks = {house.number: index + 1 for index, house in enumerate(ranked)}
    for house in chart.d1_chart.houses:
        rows.append(
            {
                "rank": ranks[house.number],
                "house": house.number,
                "sign": house.sign,
                "lord": house.lord,
                "bhavBala": _round(house.bhava_bala),
                "occupants": [p.celestial_body for p in house.occupants],
                "lordPlacedSign": house.lord_placed_sign,
                "lordPlacedHouse": house.lord_placed_house,
                "nakshatra": house.nakshatra if house.number == 1 else None,
                "pada": house.pada if house.number == 1 else None,
            }
        )
    return rows


def _d1_house_rows(chart: Any) -> list[dict[str, Any]]:
    rows = []
    for house in chart.d1_chart.houses:
        house_label = f"{house.number} (Ascendant)" if house.number == 1 else str(house.number)
        rows.append(
            {
                "house": house_label,
                "sign": house.sign,
                "planets": ", ".join(p.celestial_body for p in house.occupants) or "-",
            }
        )
    return rows


def _aspect_target_numbers(placement_house: int, offsets: list[int]) -> list[int]:
    return [((placement_house + offset - 2) % 12) + 1 for offset in offsets]


def _aspect_targets(placement_house: int, offsets: list[int]) -> str:
    if not offsets:
        return "-"
    houses = _aspect_target_numbers(placement_house, offsets)
    return ", ".join(str(house) for house in houses)


def _house_number_from_sign(sign: str, asc_sign: str) -> int:
    return ((ZODIAC_SIGNS.index(sign) - ZODIAC_SIGNS.index(asc_sign)) % 12) + 1


def _d1_house_chart_rows(chart: Any, transit_chart: Any | None = None) -> list[dict[str, Any]]:
    aspects_by_house: dict[int, list[dict[str, str]]] = {house: [] for house in range(1, 13)}
    transit_planets_by_house: dict[int, list[str]] = {house: [] for house in range(1, 13)}
    natal_asc_sign = chart.d1_chart.houses[0].sign

    for planet in chart.d1_chart.planets:
        rules = DRISHTI_RULES.get(planet.celestial_body, {})
        for stage in ("first", "second", "third", "full"):
            for target_house in _aspect_target_numbers(planet.house, rules.get(stage, [])):
                aspects_by_house[target_house].append(
                    {
                        "planet": planet.celestial_body,
                        "stage": stage,
                        "fromHouse": str(planet.house),
                        "kind": "Natal",
                    }
                )

    if transit_chart:
        for planet in transit_chart.d1_chart.planets:
            transit_house = _house_number_from_sign(planet.sign, natal_asc_sign)
            transit_planets_by_house[transit_house].append(planet.celestial_body)

            rules = DRISHTI_RULES.get(planet.celestial_body, {})
            for stage in ("first", "second", "third", "full"):
                for target_house in _aspect_target_numbers(transit_house, rules.get(stage, [])):
                    aspects_by_house[target_house].append(
                        {
                            "planet": planet.celestial_body,
                            "stage": stage,
                            "fromHouse": str(transit_house),
                            "kind": "Transit",
                        }
                    )

    rows = []
    for house in chart.d1_chart.houses:
        rows.append(
            {
                "house": house.number,
                "label": f"{house.number} (Ascendant)" if house.number == 1 else str(house.number),
                "sign": house.sign,
                "planets": [p.celestial_body for p in house.occupants],
                "transitPlanets": transit_planets_by_house[house.number],
                "aspects": aspects_by_house[house.number],
            }
        )
    return rows


def _drishti_rows(chart: Any) -> list[dict[str, Any]]:
    rows = []
    for planet in chart.d1_chart.planets:
        rules = DRISHTI_RULES.get(planet.celestial_body, {})
        rows.append(
            {
                "planet": planet.celestial_body,
                "placementHouse": planet.house,
                "first": _aspect_targets(planet.house, rules.get("first", [])),
                "second": _aspect_targets(planet.house, rules.get("second", [])),
                "third": _aspect_targets(planet.house, rules.get("third", [])),
                "full": _aspect_targets(planet.house, rules.get("full", [])),
            }
        )
    return rows


def _shadbala_rows(chart: Any) -> list[dict[str, Any]]:
    rows = []
    for planet in chart.d1_chart.planets:
        bala = planet.shadbala or {}
        sthana = bala.get("Sthanabala", {})
        kaala = bala.get("Kaalabala", {})
        total = bala.get("Shadbala", {})
        rows.append(
            {
                "planet": planet.celestial_body,
                "sthanaBala": _round(sthana.get("Total")),
                "digBala": _round(bala.get("Digbala")),
                "kalaBala": _round(kaala.get("Total")),
                "cheshtaBala": _round(bala.get("Cheshtabala")),
                "naisargikaBala": _round(bala.get("Naisargikabala")),
                "drikBala": _round(bala.get("Drikbala")),
                "total": _round(total.get("Total")),
                "rupas": _round(total.get("Rupas")),
            }
        )
    return rows


def _dasha_rows(chart_json: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    mahadashas = chart_json.get("dashas", {}).get("all", {}).get("mahadashas", {})

    if not isinstance(mahadashas, dict):
        return rows

    for md_lord, md_period in mahadashas.items():
        if not isinstance(md_period, dict):
            continue
        antardashas = md_period.get("antardashas", {})
        if not isinstance(antardashas, dict):
            return
        for ad_lord, ad_period in antardashas.items():
            if not isinstance(ad_period, dict):
                continue
            pratyantardashas = ad_period.get("pratyantardashas", {})
            if not isinstance(pratyantardashas, dict):
                continue
            for pd_lord, pd_period in pratyantardashas.items():
                if not isinstance(pd_period, dict):
                    continue
                start = pd_period.get("start") or pd_period.get("startDate") or ""
                end = pd_period.get("end") or pd_period.get("endDate") or ""
                if _period_overlaps(start, end):
                    rows.append(
                        {
                            "current": _is_current(start, end),
                            "md": md_lord,
                            "ad": ad_lord,
                            "pd": pd_lord,
                            "start": start,
                            "end": end,
                        }
                    )
    return rows


def _divisional_rows(chart: Any) -> list[dict[str, Any]]:
    rows = []
    for code in DIVISIONAL_ORDER:
        div_chart = chart.divisional_charts.get(code)
        if div_chart is None:
            rows.append(
                {
                    "code": code.upper(),
                    "name": DIVISIONAL_NAMES[code],
                    "rows": [
                        {
                            "house": house_num,
                            "houseSign": "-",
                            "houseLord": "-",
                            "planets": "Not available in jyotishganit 0.1.2" if house_num == 1 else "-",
                        }
                        for house_num in range(1, 13)
                    ],
                }
            )
            continue

        occupants_by_sign: dict[str, list[str]] = {}
        for house in div_chart.houses:
            for planet in house.occupants:
                occupants_by_sign.setdefault(planet.sign, []).append(planet.celestial_body)

        asc_index = ZODIAC_SIGNS.index(div_chart.ascendant.sign)
        chart_rows = []
        for house_num in range(1, 13):
            sign = ZODIAC_SIGNS[(asc_index + house_num - 1) % 12]
            chart_rows.append(
                {
                    "house": house_num,
                    "houseSign": sign,
                    "houseLord": SIGN_LORDS[sign],
                    "planets": ", ".join(occupants_by_sign.get(sign, [])) or "-",
                }
            )

        rows.append(
            {
                "code": code.upper(),
                "name": DIVISIONAL_NAMES[code],
                "rows": chart_rows,
            }
        )
    return rows


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/chart")
def calculate_chart(payload: ChartRequest) -> dict[str, Any]:
    try:
        birth_date = _parse_birth_datetime(payload.date, payload.time)
        chart = calculate_birth_chart(
            birth_date=birth_date,
            latitude=payload.latitude,
            longitude=payload.longitude,
            timezone_offset=payload.utc_offset,
            name=payload.name,
        )
        transit_datetime = datetime.utcnow() + timedelta(hours=payload.utc_offset)
        transit_chart = calculate_birth_chart(
            birth_date=transit_datetime,
            latitude=payload.latitude,
            longitude=payload.longitude,
            timezone_offset=payload.utc_offset,
            name="Transit",
        )
        chart_json = get_birth_chart_json(chart)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "person": {
            "name": payload.name or "Chart",
            "date": payload.date,
            "time": payload.time,
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "utcOffset": payload.utc_offset,
        },
        "ayanamsa": {
            "name": chart.ayanamsa.name,
            "value": _round(chart.ayanamsa.value),
        },
        "panchanga": chart_json.get("panchanga", {}),
        "planets": _planet_rows(chart),
        "d1Houses": _d1_house_rows(chart),
        "d1HouseChart": _d1_house_chart_rows(chart, transit_chart),
        "drishti": _drishti_rows(chart),
        "houses": _house_rows(chart),
        "shadbala": _shadbala_rows(chart),
        "dashas": _dasha_rows(chart_json),
        "divisionalCharts": _divisional_rows(chart),
    }
