"""
Backend Geo Service: OpenStreetMap Nominatim Geocoding & Haversine Distance.

Provides real-world latitude/longitude lookup for cities via OpenStreetMap's
Nominatim API with an in-memory cache and instant fallback to CITY_GEO.
"""

import json
import math
from typing import Any, Dict, Optional
import urllib.parse
import urllib.request

from knowledge_base import CITY_GEO


_GEOCODE_CACHE: Dict[str, Dict[str, Any]] = {}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Computes great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def geocode_city(city: str) -> Optional[Dict[str, Any]]:
    """
    Resolves a city name to {city, lat, lng, source}.
    Checks local CITY_GEO first, then cache, then OpenStreetMap Nominatim.
    """
    cleaned = city.strip()
    if not cleaned:
        return None

    for known, coords in CITY_GEO.items():
        if known.lower() == cleaned.lower():
            return {
                "city": known,
                "lat": coords["lat"],
                "lng": coords["lng"],
                "source": "knowledge_base",
            }

    cache_key = cleaned.lower()
    if cache_key in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[cache_key]

    query = urllib.parse.urlencode({"q": f"{cleaned}, India", "format": "json", "limit": 1})
    url = f"https://nominatim.openstreetmap.org/search?{query}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "AISmartTravelPlanner/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            results = json.loads(resp.read().decode("utf-8"))
            if results:
                entry = {
                    "city": cleaned,
                    "lat": float(results[0]["lat"]),
                    "lng": float(results[0]["lon"]),
                    "display_name": results[0].get("display_name", cleaned),
                    "source": "openstreetmap_nominatim",
                }
                _GEOCODE_CACHE[cache_key] = entry
                return entry
    except Exception:
        return None

    return None
