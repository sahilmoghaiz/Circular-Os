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


# --- Recipient requirement templates (used by data/generate_requirements.py) ---
# A recipient (a recycler or converter) wants material that meets a spec. Each template is
# modelled on a spec we READ in a real public datasheet (ids refer to data/datasheets/manifest.csv).
# The windows are clipped to what the synthetic listings can actually contain (see QUALITY_RANGES).
# basis = "sheet": numbers follow the cited sheet.  basis = "assumption": our own choice.
REQUIREMENT_TEMPLATES = {
    "PET": [
        {"name": "bottle-grade flake, strict", "iv_min": 0.76, "iv_max": 0.80, "moisture_max": 0.2,
         "contamination_max": 0.1, "basis": "sheet",
         "source": "PET-05 / PET-06 (IV 0.78-0.82, moisture <= 0.2-0.25%); contamination limit is an assumption"},
        {"name": "bottle-grade flake, standard", "iv_min": 0.72, "iv_max": 0.80, "moisture_max": 1.0,
         "contamination_max": 0.2, "basis": "sheet",
         "source": "PET-01 VANDEN flakes (IV 0.72-0.80, moisture < 1%); contamination limit is an assumption"},
        {"name": "sheet/fibre flake, loose", "iv_min": 0.64, "iv_max": 0.80, "moisture_max": 1.0,
         "contamination_max": 0.5, "basis": "sheet",
         "source": "PET-01 VANDEN flakes (IV 0.64-0.80, moisture < 1%); contamination limit is an assumption"},
    ],
    "HDPE": [
        {"name": "closure-grade, tight MFR", "mfi_temp_c": 190, "mfi_load_kg": 2.16, "mfi_min": 1.4, "mfi_max": 2.8,
         "moisture_max": 0.5, "contamination_max": 2.0, "basis": "sheet",
         "source": "HDPE-02 SACMI (MFR 1.4-2.8 at 190C/2.16kg, moisture <= 0.5%); contamination limit from Attero (< 2%)"},
        {"name": "extrusion grade 190C/5kg", "mfi_temp_c": 190, "mfi_load_kg": 5.0, "mfi_min": 2.0, "mfi_max": 3.0,
         "moisture_max": 0.2, "contamination_max": 2.0, "basis": "sheet",
         "source": "HDPE-03 Interzero recythen HDPE 2.5 (2.5 +/- 0.5 at 190C/5kg, moisture < 0.2%)"},
        {"name": "high-flow regrind 190C/5kg", "mfi_temp_c": 190, "mfi_load_kg": 5.0, "mfi_min": 8.0, "mfi_max": 36.0,
         "moisture_max": 1.0, "contamination_max": 2.0, "basis": "sheet",
         "source": "HDPE-05 and HDPE-06 plasticker sheets (MFI 10.5 and 35.95 at 190C/5kg)"},
    ],
    "PP": [
        {"name": "injection grade, mid MFR", "mfi_temp_c": 230, "mfi_load_kg": 2.16, "mfi_min": 11.0, "mfi_max": 17.0,
         "moisture_max": 0.2, "contamination_max": 5.0, "basis": "sheet",
         "source": "PP-02 Interzero recythen PP (14 +/- 3 at 230C/2.16kg, moisture < 0.2%)"},
        {"name": "injection grade, higher MFR", "mfi_temp_c": 230, "mfi_load_kg": 2.16, "mfi_min": 17.0, "mfi_max": 25.0,
         "moisture_max": 0.2, "contamination_max": 5.0, "basis": "sheet",
         "source": "PP-03 Borealis/mtm Purpolen (MFR 20 at 230C/2.16kg, moisture < 0.1%)"},
        {"name": "high-flow regrind", "mfi_temp_c": 230, "mfi_load_kg": 2.16, "mfi_min": 30.0, "mfi_max": 45.0,
         "moisture_max": 0.3, "contamination_max": 5.0, "basis": "sheet",
         "source": "PP-05 plasticker buckets regrind (MFI 46-59) clipped to listing range; PP-06 moisture < 0.3%"},
    ],
}

# Recipient generation parameters. All basis = assumption.
RECIPIENT_COUNT = 16               # of the 40 companies, some also act as recipients
REQUIREMENT_LINES_PER_RECIPIENT = (1, 2)
DEMAND_KG = {"min": 40000, "max": 160000}     # sized so total demand is about 40% of total supply
MAX_DISTANCE_KM = 1500
TOLERANCE_PCT = 20                 # within 20% beyond a limit: "conditionally compatible" (extra drying, blending)
ROAD_FACTOR = 1.3                  # road distance = 1.3 x straight-line distance
