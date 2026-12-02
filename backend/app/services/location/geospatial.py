"""Geospatial utilities and PostGIS coordinate helpers."""

import math


def format_ewkt_point(longitude: float, latitude: float) -> str:
    """Format coordinates as SRID=4326 EWKT point for PostGIS GEOGRAPHY(POINT, 4326)."""
    return f"SRID=4326;POINT({longitude} {latitude})"


def haversine_distance_meters(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    """Compute great-circle distance in meters between two WGS84 coordinates."""
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))
