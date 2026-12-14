"""Task 14b: ask a Bedrock model to read each datasheet unit and return its properties as JSON,
several times per unit, and store every answer (with the evidence quote) for later scoring.

Safe by default: with no flag it is a DRY RUN (prints prompts + a token estimate, calls nothing).
   --mock   run the whole pipeline with canned answers (tests parsing/storing, no AWS, no cost)
   --go     really call Bedrock (needs --models; stops when the token budget is used up)

Why repeat runs?  Agreement across repeated runs is one of the uncertainty signals for the paper
(Task 15). That needs temperature > 0, otherwise every run is identical.

Run from the project root, for example:
   python pipeline/genai/extract_properties.py --models nova-lite --runs 3            (dry run)
   python pipeline/genai/extract_properties.py --models nova-lite --runs 3 --mock
   python pipeline/genai/extract_properties.py --models nova-lite --runs 3 --go --units HDPE-02
"""
import argparse
import csv
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEETS = ROOT / "data" / "datasheets"
TEXT_DIR, OUT_FILE = SHEETS / "text", SHEETS / "extractions.jsonl"

REGION, PROFILE = "eu-west-3", "circularos"
# short name -> id that the probe showed WORKS from eu-west-3
MODELS = {
    "nova-micro": "eu.amazon.nova-micro-v1:0",
    "nova-lite": "eu.amazon.nova-lite-v1:0",
    "nova-2-lite": "eu.amazon.nova-2-lite-v1:0",
    "mistral-large": "mistral.mistral-large-2402-v1:0",
}
PROPS = {  # which properties apply to which polymer
    "HDPE": ["melt_flow", "moisture", "contamination", "density", "bulk_density"],
    "PP":   ["melt_flow", "moisture", "contamination", "density", "bulk_density"],
    "PET":  ["intrinsic_viscosity", "moisture", "contamination", "density", "bulk_density"],
}
CANON = {"melt_flow": "g/10min", "moisture": "%", "contamination": "%",
         "intrinsic_viscosity": "dl/g", "density": "g/cm3", "bulk_density": "g/cm3"}

SYSTEM = (
    "You extract technical properties from a recycled-plastics datasheet. "
    "Use ONLY the text given. Never use outside knowledge and never guess. "
    "If a property is not stated in the text, or is stated as 'on request' or without a number, return null for it. "
    "Reply with one JSON object and nothing else."
)

def build_prompt(polymer, text):
    fields = PROPS[polymer]
    spec = "\n".join(f'  "{p}": {{...}} or null   (canonical unit {CANON[p]})' for p in fields)
    return f"""Polymer: {polymer}

DATASHEET TEXT:
\"\"\"
{text}
\"\"\"

Return JSON with exactly these keys:
{spec}

Each non-null property is an object:
  "printed": the value exactly as printed, with its unit (string),
  "qualifier": one of "exact", "range", "max", "min", "plusminus",
  "low": number in the canonical unit (for exact/max/min use the same number in low and high),
  "high": number in the canonical unit,
  "unit_ok": false if the printed unit is impossible or inconsistent for this property, else true,
  "test_temp_c": number or null   (melt_flow only: test temperature in C),
  "test_load_kg": number or null  (melt_flow only: load in kg),
  "evidence": a short exact quote from the text that supports it.
Rules: convert units to the canonical unit (for example kg/m3 to g/cm3, ppm to %). Decimal commas are decimals (1,4 means 1.4).
"density" is the material density; "bulk_density" is the bulk density of the loose material - never mix them up.
For "x +/- y" use qualifier "plusminus" with low = x - y and high = x + y.
If unit_ok is false, still fill "printed" and "evidence" but set low and high to null."""

def parse_json(raw):
    s = raw.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.S).strip()
    try:
        return json.loads(s), None
    except Exception:
        m = re.search(r"\{.*\}", s, flags=re.S)
        if m:
            try:
                return json.loads(m.group(0)), None
            except Exception as e:
                return None, f"json_error: {e}"
        return None, "no_json_found"

def converse_with_backoff(client, model_id, prompt, temperature, tries=5):
    for attempt in range(tries):
        try:
            return client.converse(
                modelId=model_id,
                system=[{"text": SYSTEM}],
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": 1500, "temperature": temperature},
            )
        except Exception as e:
            if "Throttling" in type(e).__name__ + str(e) and attempt < tries - 1:
                time.sleep(5 * (attempt + 1))          # 5s, 10s, 15s, 20s
                continue
            raise

def est_tokens(s):                      # crude: about 3.5 characters per token
    return int(len(s) / 3.5) + 1

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True, help="comma list from: " + ", ".join(MODELS))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--units", default="", help="comma list of sheet_ids (default: all)")
    ap.add_argument("--temperature", type=float, default=0.5)
    ap.add_argument("--max-total-tokens", type=int, default=150_000, help="stop when input+output tokens used reach this")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--mock", action="store_true")
    mode.add_argument("--go", action="store_true")
    a = ap.parse_args()

    with open(SHEETS / "label_sheets.csv", encoding="utf-8") as f:
        polymer = {r["sheet_id"]: r["polymer"] for r in csv.DictReader(f)}
    units = [u for u in sorted(polymer) if not a.units or u in a.units.split(",")]
    models = a.models.split(",")
    for m in models:
        if m not in MODELS:
            raise SystemExit(f"unknown model {m}")

    done = set()
    if OUT_FILE.exists():
        with open(OUT_FILE, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if not r.get("mock") and r.get("parsed"):      # failed calls are retried
                    done.add((r["sheet_id"], r["model"], r["run"]))

    jobs = [(u, m, r) for m in models for u in units for r in range(1, a.runs + 1)
            if a.mock or (u, m, r) not in done]
    prompts = {u: build_prompt(polymer[u], (TEXT_DIR / f"{u}.txt").read_text(encoding="utf-8")) for u in units}
    est_in = sum(est_tokens(SYSTEM + prompts[u]) for u, _, _ in jobs)
    est_out = len(jobs) * 350
    print(f"{len(jobs)} calls ({len(units)} units x {len(models)} models x {a.runs} runs, minus already done)")
    print(f"estimated tokens: ~{est_in:,} in + ~{est_out:,} out = ~{est_in + est_out:,}   (budget {a.max_total_tokens:,})")
    if not (a.mock or a.go):
        u = units[0]
        print("\nDRY RUN - nothing was called. Example prompt for", u, "\n" + "-" * 60 + "\n" + prompts[u][:1800] + "\n...")
        return
    if est_in + est_out > a.max_total_tokens and a.go:
        raise SystemExit("estimate exceeds --max-total-tokens; raise the budget on purpose or run fewer units/runs")

    client = None
    if a.go:
        import boto3
        client = boto3.Session(profile_name=PROFILE, region_name=REGION).client("bedrock-runtime")

    used = 0
    with open(OUT_FILE, "a", encoding="utf-8") as out:
        for n, (u, m, r) in enumerate(jobs, 1):
            if a.mock:
                canned = {p: None for p in PROPS[polymer[u]]}
                raw, tin, tout, err = "```json\n" + json.dumps(canned) + "\n```", 0, 0, None
            else:
                if used >= a.max_total_tokens:
                    print(f"token budget reached after {n-1} calls - stopping")
                    break
                time.sleep(0.7)                                 # stay under the rate limit
                try:
                    resp = converse_with_backoff(client, MODELS[m], prompts[u], a.temperature)
                    raw = resp["output"]["message"]["content"][0].get("text", "")
                    tin, tout, err = resp["usage"]["inputTokens"], resp["usage"]["outputTokens"], None
                except Exception as e:
                    raw, tin, tout, err = "", 0, 0, f"{type(e).__name__}: {str(e)[:200]}"
            used += tin + tout
            parsed, perr = parse_json(raw) if raw else (None, err or "empty")
            rec = dict(sheet_id=u, model=m, run=r, temperature=a.temperature, tokens_in=tin, tokens_out=tout,
                       error=err or perr, parsed=parsed, raw=raw, mock=a.mock, ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            print(f"{n:4d}/{len(jobs)} {u:10s} {m:12s} run{r}  tokens {tin}+{tout}  {'OK' if parsed else 'FAIL: ' + str(err or perr)}")
    print(f"\ntokens used this session: {used:,}   results appended to {OUT_FILE}")

if __name__ == "__main__":
    main()
