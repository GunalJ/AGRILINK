"""Geospatial distance and mandi coordinate helpers."""

import math
from typing import Dict, Tuple


MANDI_COORDINATES: Dict[str, Tuple[float, float]] = {
    "Nashik APMC": (19.9975, 73.7898),
    "Pune APMC": (18.4896, 73.8685),
    "Lasalgaon APMC": (20.1436, 74.2397),
    "Mumbai Vashi APMC": (19.0760, 73.0080),
    "Nagpur Kalamna APMC": (21.1588, 79.1476),
    "Solapur APMC": (17.6599, 75.9064),
    "Satara APMC": (17.6805, 74.0183),
    "Kolhapur APMC": (16.7050, 74.2433),
    "Ahmednagar APMC": (19.0948, 74.7480),
    "Indore Devi Ahilya APMC": (22.7196, 75.8577),
    "Azadpur Mandi Delhi": (28.7041, 77.1725),
    "Bengaluru Yeshwanthpur APMC": (13.0285, 77.5400),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two GPS points."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return round(2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


def get_mandi_distance_km(origin: str, destination: str) -> float:
    """Return estimated road-adjusted distance (1.22x haversine) between mandis."""
    if origin == destination:
        return 0.0
    c1 = MANDI_COORDINATES.get(origin)
    c2 = MANDI_COORDINATES.get(destination)
    if not c1 or not c2:
        return 120.0
    straight = haversine_km(c1[0], c1[1], c2[0], c2[1])
    return round(straight * 1.22, 1)
