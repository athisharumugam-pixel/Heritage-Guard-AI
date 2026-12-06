"""Conservation cleaning rules and condition definitions for SMART HERITAGE GUARD."""

from typing import Dict, Optional, TypedDict


class CleaningRule(TypedDict):
    defect_type: str
    recommended_method: str
    alternative_method: Optional[str]
    action_note: Optional[str]
    safety_level: str
    color_hex: str
    rgb: tuple[int, int, int]
    explanation: str


CLEANING_RULES: Dict[str, CleaningRule] = {
    "Dust": {
        "defect_type": "Dust",
        "recommended_method": "Air blower.",
        "alternative_method": None,
        "action_note": None,
        "safety_level": "Non-Contact",
        "color_hex": "#D4BA94",
        "rgb": (212, 186, 148),
        "explanation": "Removes loose dust particles from the monument surface.",
    },
    "Algae": {
        "defect_type": "Algae",
        "recommended_method": "Soft brush.",
        "alternative_method": (
            "Specialist-approved laser treatment, only when appropriate "
            "for the monument material."
        ),
        "action_note": None,
        "safety_level": "Gentle Surface Care",
        "color_hex": "#729E56",
        "rgb": (114, 158, 86),
        "explanation": "Helps remove algae while minimising damage to the surface.",
    },
    "Stains": {
        "defect_type": "Stains",
        "recommended_method": "Controlled water-based cleaning.",
        "alternative_method": None,
        "action_note": None,
        "safety_level": "Controlled Cleaning",
        "color_hex": "#D99B26",
        "rgb": (217, 155, 38),
        "explanation": (
            "Helps remove suitable stains using an appropriate "
            "material-safe cleaning method."
        ),
    },
    "Cracks": {
        "defect_type": "Cracks",
        "recommended_method": "No automatic cleaning.",
        "alternative_method": None,
        "action_note": "Flag for human inspection and conservation expert assessment.",
        "safety_level": "Protected — Never Auto-Clean",
        "color_hex": "#E05A47",
        "rgb": (224, 90, 71),
        "explanation": "Never send cracks to automatic cleaning.",
    },
}
