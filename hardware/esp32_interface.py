"""Future ESP32 hardware integration interface for SMART HERITAGE GUARD.

Placeholder schema and safety filter only. Motor control and hardware
communication are intentionally NOT implemented yet.
"""

from typing import Dict, List
from data.demo_data import CLEANING_RULES


def build_cleaning_command_payload(detections: List[Dict]) -> List[Dict]:
    """Prepare a hardware-safe cleaning queue for future ESP32 integration.

    Cracks are strictly excluded from automatic cleaning commands and marked
    for human inspection only.
    """
    queue: List[Dict] = []
    for det in detections:
        dtype = det["defect_type"]
        rule = CLEANING_RULES.get(dtype)
        if rule is None:
            continue

        is_crack = dtype == "Cracks"
        queue.append(
            {
                "defect_type": dtype,
                "x_coord": det["x_coord"],
                "y_coord": det["y_coord"],
                "z_coord": det.get("z_coord", "N/A"),
                "auto_clean_permitted": not is_crack,
                "recommended_method": rule["recommended_method"],
            }
        )
    return queue
