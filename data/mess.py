"""Inject realistic mess into clean listings to make raw submissions.

The raw file is what the pipeline receives: text only, with the problems real
submissions have. Every change is written to a log, so later we can measure
how well cleaning and validation did.

Three kinds of mess:
  fixable     cleaning (task 7) should repair it
  rejectable  validation (task 8) should send the row to quarantine
  info_loss   a value is missing but the row is still accepted

All rates below are assumptions (basis = assumption). Change them in RATES.
"""

from datetime import datetime, timedelta

from config import plastics

# --- Settings ----------------------------------------------------------------

RATES = {
    # rejectable
    "missing_required": 0.02,        # per row
    "impossible_value": 0.015,       # per row
    "decimal_slip": 0.01,            # per row
    "mfi_condition_dropped": 0.03,   # per row
    "unknown_company": 0.01,         # per row
    "future_date": 0.01,             # per row
    # information lost but still accepted
    "missing_optional": 0.08,        # per optional cell
    # fixable
    "tonnes": 0.30,                  # per row
    "kg_unit_variant": 0.15,         # per row not given in tonnes
    "percent_sign": 0.10,            # per row
    "decimal_comma": 0.10,           # per number that has a decimal point
    "date_format": 0.20,             # per row
    "text_variant": 0.15,            # per row
    "whitespace": 0.10,              # per row
    "duplicate": 0.03,               # per row
}

# Columns of the raw file. Everything is text; quantity has a separate unit.
RAW_COLUMNS = [
    "listing_id", "company_id", "polymer_type", "form", "source_type",
    "quantity", "quantity_unit", "location",
    "declared_moisture_pct", "declared_contamination_pct", "declared_iv_dl_g",
    "declared_mfi", "declared_mfi_temp_c", "declared_mfi_load_kg",
    "declared_color", "posted_at",
]

# Columns of the mess log.
EVENT_COLUMNS = [
    "listing_id", "field", "mess_type", "kind",
    "clean_value", "raw_value", "detectable",
]

NUMERIC_FIELDS = [
    "declared_moisture_pct", "declared_contamination_pct",
    "declared_iv_dl_g", "declared_mfi",
]
OPTIONAL_FIELDS = NUMERIC_FIELDS + ["declared_color", "source_type"]
REQUIRED_FIELDS = ["company_id", "polymer_type", "form", "quantity", "location", "posted_at"]
TEXT_FIELDS = ["polymer_type", "form", "source_type", "declared_color", "location"]
COMMA_FIELDS = ["quantity"] + NUMERIC_FIELDS + ["declared_mfi_load_kg"]

# Impossible values a field can be given.
IMPOSSIBLE = {
    "declared_moisture_pct": ["140", "-2"],
    "declared_contamination_pct": ["-1.5", "150"],
    "quantity": ["-500", "0"],
    "declared_mfi": ["0", "-3"],
    "declared_iv_dl_g": ["0", "-0.5"],
}

KG_UNITS = ["KG", "Kg", "kgs"]
TONNE_UNITS = ["t", "tonnes", "MT", "tonne"]

CLEAN_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
# Formats that keep the full timestamp, so the original can be recovered.
DATE_FORMATS = ["%d/%m/%Y %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%d-%b-%Y %H:%M:%S"]

# Spelling variants. Anything not listed also gets upper, lower and capitalized
# versions of the clean value.
TEXT_VARIANTS = {
    "polymer_type": {
        "PET": ["polyethylene terephthalate", "P.E.T."],
        "HDPE": ["Hd-pe", "High Density Polyethylene"],
        "PP": ["Polypropylene", "poly propylene"],
    },
    "form": {
        "flakes": ["flake"],
        "pellets": ["pellet"],
        "bales": ["bale"],
        "regrind": ["re-grind"],
    },
    "source_type": {
        "post-industrial": ["post industrial", "postindustrial"],
        "post-consumer": ["post consumer", "postconsumer"],
    },
    "declared_color": {
        "clear": ["transparent"],
        "mixed": ["mix", "multicolor"],
    },
}


# --- Helpers -----------------------------------------------------------------

def to_text(value):
    """Turn a value into text; None becomes an empty cell."""
    return "" if value is None else str(value)


def is_positive_number(text):
    try:
        return float(text) > 0
    except ValueError:
        return False


def text_variant(rng, field, value):
    """Return a different spelling of a clean text value."""
    options = list(TEXT_VARIANTS.get(field, {}).get(value, []))
    options += [value.upper(), value.lower(), value.capitalize()]
    options = [o for o in options if o != value]
    return rng.choice(options)


def plausible_range(listing, field):
    """Realistic bounds for a declared value, from the plastics config."""
    polymer = listing["polymer_type"]
    quality = plastics.QUALITY_RANGES[polymer]
    bounds = None
    if field == "declared_moisture_pct":
        bounds = quality["moisture_pct"]
    elif field == "declared_contamination_pct":
        bounds = quality["contamination_pct"]
    elif field == "declared_iv_dl_g":
        bounds = quality.get("iv_dl_g")
    elif field == "declared_mfi":
        for cond in plastics.MFI_RANGES.get(polymer, []):
            if (cond["temp_c"] == listing["declared_mfi_temp_c"]
                    and cond["load_kg"] == listing["declared_mfi_load_kg"]):
                bounds = cond
    return (bounds["min"], bounds["max"]) if bounds else None


def base_row(listing):
    """The clean listing as text, in raw-file layout (quantity in kg)."""
    row = {col: to_text(listing.get(col)) for col in RAW_COLUMNS}
    row["quantity"] = to_text(listing["quantity_kg"])
    row["quantity_unit"] = "kg"
    return row


# --- The injection -------------------------------------------------------------

def inject_mess(rng, listings, reference_date, rates=RATES):
    """Return (raw_rows, events).

    raw_rows -> messy rows, text only, with duplicates added at the end.
    events   -> one row per change made: what, where, kind, and the values
                before and after. 'detectable' says whether a plausibility
                check against the config ranges could catch a decimal slip.
    """
    events = []
    raw_rows = []
    duplicates = []

    def log(listing_id, field, mess_type, kind, clean_value, raw_value, detectable=True):
        events.append({
            "listing_id": listing_id, "field": field, "mess_type": mess_type,
            "kind": kind, "clean_value": clean_value, "raw_value": raw_value,
            "detectable": detectable,
        })

    for listing in listings:
        lid = listing["listing_id"]
        raw = base_row(listing)
        clean = dict(raw)

        # ---- rejectable ----
        if rng.random() < rates["missing_required"]:
            field = rng.choice(REQUIRED_FIELDS)
            raw[field] = ""
            log(lid, field, "missing_required", "rejectable", clean[field], "")

        if rng.random() < rates["impossible_value"]:
            candidates = [f for f in IMPOSSIBLE if raw[f] != ""]
            if candidates:
                field = rng.choice(candidates)
                raw[field] = rng.choice(IMPOSSIBLE[field])
                log(lid, field, "impossible_value", "rejectable", clean[field], raw[field])

        if rng.random() < rates["decimal_slip"]:
            candidates = [f for f in NUMERIC_FIELDS if raw[f] != ""]
            if candidates:
                field = rng.choice(candidates)
                factor = rng.choice([10, 0.1])
                new_value = round(float(raw[field]) * factor, 4)
                bounds = plausible_range(listing, field)
                detectable = bounds is not None and not (bounds[0] <= new_value <= bounds[1])
                raw[field] = str(new_value)
                log(lid, field, "decimal_slip", "rejectable", clean[field], raw[field], detectable)

        if rng.random() < rates["mfi_condition_dropped"]:
            if raw["declared_mfi"] != "" and raw["declared_mfi_temp_c"] != "":
                raw["declared_mfi_temp_c"] = ""
                raw["declared_mfi_load_kg"] = ""
                log(lid, "declared_mfi_temp_c|declared_mfi_load_kg",
                    "mfi_condition_dropped", "rejectable",
                    clean["declared_mfi_temp_c"] + "|" + clean["declared_mfi_load_kg"], "|")

        if rng.random() < rates["unknown_company"]:
            if raw["company_id"] != "":
                raw["company_id"] = "C999"
                log(lid, "company_id", "unknown_company", "rejectable",
                    clean["company_id"], raw["company_id"])

        if rng.random() < rates["future_date"]:
            if raw["posted_at"] != "":
                days = rng.randint(1, 30)
                raw["posted_at"] = (reference_date + timedelta(days=days)).strftime(CLEAN_DATE_FORMAT)
                log(lid, "posted_at", "future_date", "rejectable",
                    clean["posted_at"], raw["posted_at"])

        # ---- information lost, row still accepted ----
        for field in OPTIONAL_FIELDS:
            if raw[field] != "" and rng.random() < rates["missing_optional"]:
                raw[field] = ""
                log(lid, field, "missing_optional", "info_loss", clean[field], "")

        # ---- fixable ----
        if is_positive_number(raw["quantity"]) and rng.random() < rates["tonnes"]:
            raw["quantity"] = str(round(float(raw["quantity"]) / 1000, 3))
            raw["quantity_unit"] = rng.choice(TONNE_UNITS)
            log(lid, "quantity|quantity_unit", "tonnes", "fixable",
                clean["quantity"] + " kg", raw["quantity"] + " " + raw["quantity_unit"])
        elif rng.random() < rates["kg_unit_variant"]:
            raw["quantity_unit"] = rng.choice(KG_UNITS)
            log(lid, "quantity_unit", "unit_variant", "fixable", "kg", raw["quantity_unit"])

        if rng.random() < rates["percent_sign"]:
            candidates = [f for f in ("declared_moisture_pct", "declared_contamination_pct")
                          if raw[f] != ""]
            if candidates:
                field = rng.choice(candidates)
                before = raw[field]
                raw[field] = before + rng.choice(["%", " %"])
                log(lid, field, "percent_sign", "fixable", clean[field], raw[field])

        for field in COMMA_FIELDS:
            if "." in raw[field] and rng.random() < rates["decimal_comma"]:
                raw[field] = raw[field].replace(".", ",")
                log(lid, field, "decimal_comma", "fixable", clean[field], raw[field])

        if raw["posted_at"] != "" and rng.random() < rates["date_format"]:
            parsed = datetime.strptime(raw["posted_at"], CLEAN_DATE_FORMAT)
            raw["posted_at"] = parsed.strftime(rng.choice(DATE_FORMATS))
            log(lid, "posted_at", "date_format", "fixable", clean["posted_at"], raw["posted_at"])

        if rng.random() < rates["text_variant"]:
            candidates = [f for f in TEXT_FIELDS if raw[f] != ""]
            if candidates:
                field = rng.choice(candidates)
                raw[field] = text_variant(rng, field, raw[field])
                log(lid, field, "text_variant", "fixable", clean[field], raw[field])

        if rng.random() < rates["whitespace"]:
            candidates = [f for f in TEXT_FIELDS if raw[f] != ""]
            if candidates:
                field = rng.choice(candidates)
                left, right = rng.choice([(" ", ""), ("", " "), (" ", " ")])
                raw[field] = left + raw[field] + right
                log(lid, field, "whitespace", "fixable", clean[field], raw[field])

        raw_rows.append(raw)

        if rng.random() < rates["duplicate"]:
            duplicates.append(dict(raw))
            log(lid, "*", "duplicate_row", "fixable", "", "")

    raw_rows.extend(duplicates)
    return raw_rows, events
