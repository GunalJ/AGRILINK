"""Domain validation constants and helper functions."""

from typing import Dict, Tuple


SUPPORTED_CROPS = ("Tomato", "Onion", "Potato", "Banana", "Grapes", "Pomegranate", "Mango")
QUALITY_GRADES = ("A", "B", "C")

# Safe storage bounds: (min_temp_c, max_temp_c, min_humidity_pct, max_humidity_pct, max_safe_days)
CROP_SAFE_RANGES: Dict[str, Tuple[float, float, float, float, int]] = {
    "Tomato": (10.0, 14.0, 85.0, 95.0, 10),
    "Onion": (0.0, 4.0, 65.0, 75.0, 30),
    "Potato": (4.0, 8.0, 85.0, 95.0, 45),
    "Banana": (13.0, 15.0, 85.0, 95.0, 12),
    "Grapes": (-0.5, 2.0, 90.0, 95.0, 21),
    "Pomegranate": (5.0, 8.0, 90.0, 95.0, 28),
    "Mango": (12.0, 14.0, 85.0, 90.0, 14),
}


def validate_crop_name(crop: str) -> str:
    """Normalize and validate crop name."""
    normalized = crop.strip().title()
    if normalized not in SUPPORTED_CROPS:
        raise ValueError(f"Unsupported crop '{crop}'. Supported: {', '.join(SUPPORTED_CROPS)}")
    return normalized


def validate_quality_grade(grade: str) -> str:
    """Normalize and validate quality grade."""
    normalized = grade.strip().upper()
    if normalized not in QUALITY_GRADES:
        raise ValueError(f"Unsupported grade '{grade}'. Supported: {', '.join(QUALITY_GRADES)}")
    return normalized
