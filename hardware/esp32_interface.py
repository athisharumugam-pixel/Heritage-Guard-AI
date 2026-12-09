"""ESP32 hardware integration interface for SMART HERITAGE GUARD.

Preserves payload schema and safety checks for future ESP32 hardware integration.
Motor control and hardware communication are NOT activated unless an ESP32
device is genuinely connected and responding.
"""

from typing import Dict, List, Optional
from data.demo_data import CLEANING_RULES


ESP32_STATUS_STATES = (
    "Waiting for ESP32 connection",
    "Ready to clean",
    "Cleaning in progress",
    "Cleaning completed",
    "Cleaning failed",
)


def check_esp32_connection(endpoint_or_port: Optional[str] = None) -> Dict:
    """Check whether an ESP32 controller is connected and responding.

    Currently returns disconnected unless a verified hardware transport is
    configured and reachable. Never fakes a live connection.
    """
    if not endpoint_or_port:
        return {
            "connected": False,
            "status": "Waiting for ESP32 connection",
            "message": "ESP32 not connected – cleaning cannot start.",
        }

    # Future hardware check hook (serial / Wi-Fi health probe) goes here.
    return {
        "connected": False,
        "status": "Waiting for ESP32 connection",
        "message": "ESP32 not connected – cleaning cannot start.",
    }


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
                "defect_number": det.get("defect_number"),
                "defect_type": dtype,
                "photo_index": det.get("photo_index", 1),
                "x_coord": det["x_coord"],
                "y_coord": det["y_coord"],
                "z_coord": det.get("z_coord", "N/A"),
                "auto_clean_permitted": not is_crack,
                "recommended_method": (
                    "Human Inspection Required." if is_crack else rule["recommended_method"]
                ),
            }
        )
    return queue


def request_single_defect_clean(
    defect: Dict,
    endpoint_or_port: Optional[str] = None,
) -> Dict:
    """Validate safety rules and ESP32 availability before cleaning one defect."""
    defect_num = defect.get("defect_number")
    dtype = defect.get("defect_type", "")
    rule = CLEANING_RULES.get(dtype, {})

    if dtype == "Cracks":
        return {
            "defect_number": defect_num,
            "defect_type": dtype,
            "allowed": False,
            "esp32_status": "Human Inspection Required.",
            "message": (
                f"Defect {defect_num} ({dtype}): Human Inspection Required. "
                "Automatic cleaning is disabled for cracks."
            ),
            "command_payload": None,
        }

    conn = check_esp32_connection(endpoint_or_port)
    payload = build_cleaning_command_payload([defect])[0]

    if not conn["connected"]:
        return {
            "defect_number": defect_num,
            "defect_type": dtype,
            "allowed": True,
            "esp32_status": conn["status"],
            "message": conn["message"],
            "command_payload": payload,
        }

    # Future ESP32 command dispatch would occur here only after verified ACK.
    return {
        "defect_number": defect_num,
        "defect_type": dtype,
        "allowed": True,
        "esp32_status": "Ready to clean",
        "message": f"Command queued for Defect {defect_num} ({dtype}).",
        "command_payload": payload,
    }


def request_clean_all(
    detections: List[Dict],
    endpoint_or_port: Optional[str] = None,
) -> Dict:
    """Validate safety rules and ESP32 availability for all eligible defects."""
    eligible = [d for d in detections if d.get("defect_type") != "Cracks"]
    skipped_cracks = [d for d in detections if d.get("defect_type") == "Cracks"]

    if not eligible:
        return {
            "started": False,
            "esp32_status": "Human Inspection Required.",
            "message": "No eligible defects for automatic cleaning (cracks require human inspection).",
            "eligible_numbers": [],
            "skipped_crack_numbers": [d.get("defect_number") for d in skipped_cracks],
        }

    conn = check_esp32_connection(endpoint_or_port)
    if not conn["connected"]:
        return {
            "started": False,
            "esp32_status": conn["status"],
            "message": conn["message"],
            "eligible_numbers": [d.get("defect_number") for d in eligible],
            "skipped_crack_numbers": [d.get("defect_number") for d in skipped_cracks],
        }

    return {
        "started": False,
        "esp32_status": "Ready to clean",
        "message": "Ready to dispatch cleaning sequence.",
        "eligible_numbers": [d.get("defect_number") for d in eligible],
        "skipped_crack_numbers": [d.get("defect_number") for d in skipped_cracks],
    }
