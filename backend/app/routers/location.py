
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException

from app.core.cache import get_cache, set_cache


router = APIRouter(
    prefix="/api/locations",
    tags=["Locations"],
)

PSGC_BASE_URL = "https://psgc.cloud/api/v2"
PSGC_CACHE_TTL = 86400  # 24 hours


def correct_psgc_encoding(value: Any) -> Any:
    """
    Correct known UTF-8 mojibake characters in PSGC data.
    """
    if isinstance(value, str):
        return (
            value
            .replace("Ã±", "ñ")
            .replace("Ã‘", "Ñ")
        )

    if isinstance(value, list):
        return [correct_psgc_encoding(item) for item in value]

    if isinstance(value, dict):
        return {
            key: correct_psgc_encoding(item)
            for key, item in value.items()
        }

    return value


async def fetch_psgc_data(endpoint: str) -> list[dict[str, Any]]:
    cache_key = f"psgc:{endpoint}"

    # Return cached data when available.
    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return cached_data

    url = f"{PSGC_BASE_URL}{endpoint}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()

        payload = response.json()

        # PSGC Cloud may return data inside a "data" object.
        if isinstance(payload, dict):
            data = payload.get("data", [])
        else:
            data = payload

        if not isinstance(data, list):
            raise ValueError("Invalid PSGC response format.")

        # Correct known malformed characters before caching.
        data = correct_psgc_encoding(data)

        # Cache successfully retrieved and corrected location data.
        set_cache(
            cache_key,
            data,
            PSGC_CACHE_TTL,
        )

        return data

    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            status_code=502,
            detail="PSGC service is currently unavailable.",
        )


@router.get("/regions")
async def get_regions():
    return await fetch_psgc_data("/regions")


@router.get("/provinces")
async def get_provinces():
    return await fetch_psgc_data("/provinces")


@router.get("/provinces/{province_code}/cities-municipalities")
async def get_cities_municipalities(province_code: str):
    return await fetch_psgc_data(
        f"/provinces/{province_code}/cities-municipalities"
    )


@router.get("/cities-municipalities/{city_code}/barangays")
async def get_barangays(city_code: str):
    return await fetch_psgc_data(
        f"/cities-municipalities/{city_code}/barangays"
    )