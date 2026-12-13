"""Plastics industry configuration for the synthetic data generator.

This file holds data only (no logic). Every numeric range records where it
comes from:
  basis = "sheet"       -> bound taken from a real public datasheet (see source)
  basis = "assumption"  -> our own choice, to be revisited

The ranges are BOUNDS for the true values of a lot. How values are spread
inside a range is decided by the generator and is an assumption.
"""

POLYMERS = ["PET", "HDPE", "PP"]

# Allowed values (also used later by the SQL validation rules).
FORMS = ["flakes", "pellets", "bales", "regrind"]
SOURCE_TYPES = ["post-industrial", "post-consumer"]
PRICE_TYPES = ["free", "fixed", "negotiable"]
COLORS = ["clear", "mixed", "white", "blue", "green", "black", "other"]

# Forms we expect to see for each polymer. basis = assumption.
FORMS_BY_POLYMER = {
    "PET": ["flakes", "bales"],
    "HDPE": ["regrind", "pellets", "bales"],
    "PP": ["regrind", "pellets", "bales"],
}

# Colors we expect for each polymer. basis = assumption, loosely based on
# the colors named on the datasheets we read.
COLORS_BY_POLYMER = {
    "PET": ["clear", "blue", "mixed"],
    "HDPE": ["mixed", "green", "blue", "black"],
    "PP": ["mixed", "black", "other"],
}

# Lot size in kg. basis = sheet: datasheets mention big bags of about
# 650 to 1000 kg and truck loads of 22 to 24 tonnes.
QUANTITY_KG = {"min": 650, "max": 24000}

# True moisture and contamination bounds, in percent.
QUALITY_RANGES = {
    "PET": {
        "moisture_pct": {
            "min": 0.05, "max": 1.0,
            "basis": "sheet",
            "source": "Veolia MultiPet C-01 spec sheet (humidity <= 1%)",
        },
        "contamination_pct": {
            "min": 0.0, "max": 0.5,
            "basis": "assumption",
            "source": "Veolia lists ppm-level limits (PVC <= 5 ppm, other <= 25 ppm); "
                      "we allow poorer lots up to 0.5%",
        },
        # PET is graded by intrinsic viscosity, not melt flow.
        "iv_dl_g": {
            "min": 0.64, "max": 0.80,
            "basis": "sheet",
            "source": "VANDEN PET catalogue 2025 (IV ranges 0.64-0.80 dL/g)",
        },
    },
    "HDPE": {
        "moisture_pct": {
            "min": 0.05, "max": 1.0,
            "basis": "assumption",
            "source": "most HDPE regrind sheets do not state moisture",
        },
        "contamination_pct": {
            "min": 0.1, "max": 2.0,
            "basis": "sheet",
            "source": "Attero HDPE regrind sheet (PP content < 2%)",
        },
    },
    "PP": {
        "moisture_pct": {
            "min": 0.02, "max": 0.8,
            "basis": "sheet",
            "source": "Vinmar VERDANT RRPH1020 sheet (moisture 0.02-0.80%)",
        },
        "contamination_pct": {
            "min": 0.1, "max": 5.0,
            "basis": "sheet",
            "source": "Attero PP regrind sheet (HDPE content < 5%)",
        },
    },
}

# Melt flow index bounds in g/10 min, per test condition.
# A melt flow value is only meaningful together with its test conditions.
# PET has none (graded by IV instead).
MFI_RANGES = {
    "HDPE": [
        {
            "temp_c": 190, "load_kg": 2.16, "min": 0.2, "max": 3.0,
            "basis": "sheet",
            "source": "Attero HDPE regrind sheet (0.5 at 190 C / 2.16 kg)",
        },
        {
            "temp_c": 190, "load_kg": 5.0, "min": 2.5, "max": 36.0,
            "basis": "sheet",
            "source": "Attero (2.5-3.0) and plasticker.de regrind sheets (10.5 and ~36)",
        },
    ],
    "PP": [
        {
            "temp_c": 230, "load_kg": 2.16, "min": 5.0, "max": 45.0,
            "basis": "sheet",
            "source": "Vinmar VERDANT series (5-45) and Attero PP regrind (16-20)",
        },
    ],
}

# Not set yet, deliberately. Needs real sourced data before we choose values.
PRICE_PER_KG = None  # TODO: find sourced market price data
