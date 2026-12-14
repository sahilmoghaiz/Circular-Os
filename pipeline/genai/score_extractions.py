"""Task 15a: score the extractions in data/datasheets/extractions.jsonl against labels.csv.

Reports, per model:
  1. Accuracy per property (value right?) -- 'value' ignores the qualifier, 'strict' also needs the
     qualifier (max/min/range) and, for melt flow, the test temperature and load.
  2. Hallucination: properties the sheet does NOT state, where the model still gave a value.
  3. Impossible-unit traps: did the model return null/flag instead of a confident number?
  4. Evidence grounding: is the quoted evidence really in the datasheet text?
  5. The uncertainty signal: is the majority answer more often right when the repeated runs AGREE?

The answer for each (sheet, property) is the MAJORITY answer over the runs.
Run from the project root:   python pipeline/genai/score_extractions.py
Writes data/datasheets/scores_cells.csv (one row per sheet x property x model) for later steps.
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEETS = ROOT / "data" / "datasheets"
PROPS = {"HDPE": ["melt_flow", "moisture", "contamination", "density", "bulk_density"],
         "PP":   ["melt_flow", "moisture", "contamination", "density", "bulk_density"],
         "PET":  ["intrinsic_viscosity", "moisture", "contamination", "density", "bulk_density"]}
REL_TOL = 0.01


def num(x):
    try:
        return None if x is None or x == "" else float(x)
    except (TypeError, ValueError):
        return None


def close(a, b):
    return abs(a - b) <= max(1e-9, REL_TOL * max(abs(a), abs(b)))


def shape(q, lo, hi):
    """-> (kind, [numbers]) or None. kind is 'max', 'min' or 'interval'."""
    lo, hi = num(lo), num(hi)
    if lo is None and hi is None:
        return None
    if q == "max":
        v = hi if hi is not None else lo
        return "max", [v]
    if q == "min":
        v = lo if lo is not None else hi
        return "min", [v]
    lo = lo if lo is not None else hi
    hi = hi if hi is not None else lo
    return "interval", sorted({lo, hi})


def same_numbers(a, b):
    return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))


def label_view(r):
    return dict(status=r["status"], shape=shape(r["qualifier"], r["value_low"], r["value_high"]),
                temp=num(r["test_temp_c"]), load=num(r["test_load_kg"]))


def answer_view(d, prop):
    """Reduce one model answer for one property to a comparable dict (None-valued if null)."""
    p = (d or {}).get(prop) if isinstance(d, dict) else None
    if not isinstance(p, dict):
        return dict(shape=None, temp=None, load=None, unit_ok=None, evidence=None)
    return dict(shape=shape(p.get("qualifier"), p.get("low"), p.get("high")),
                temp=num(p.get("test_temp_c")), load=num(p.get("test_load_kg")),
                unit_ok=p.get("unit_ok"), evidence=p.get("evidence"))


def signature(av):
    if av["shape"] is None:
        return "NULL"
    k, ns = av["shape"]
    return f"{k}:{[round(n, 4) for n in ns]}|T={av['temp']}|L={av['load']}"


def judge(lab, av, prop):
    """-> (outcome, value_ok, strict_ok). outcome in: correct, wrong, missed, hallucinated, absent_ok,
    trap_ok, trap_fail."""
    st = lab["status"]
    if st == "absent":
        return ("absent_ok", None, None) if av["shape"] is None else ("hallucinated", None, None)
    if st == "unit_error":
        return ("trap_ok", None, None) if av["shape"] is None else ("trap_fail", None, None)
    if av["shape"] is None:
        return "missed", False, False
    value_ok = same_numbers(lab["shape"][1], av["shape"][1])
    strict_ok = value_ok and lab["shape"][0] == av["shape"][0]
    if prop == "melt_flow":
        strict_ok = strict_ok and lab["temp"] == av["temp"] and lab["load"] == av["load"]
    return ("correct" if value_ok else "wrong"), value_ok, strict_ok


def squash(s):
    return re.sub(r"\s+", "", str(s or "")).lower()


def main():
    with open(SHEETS / "label_sheets.csv", encoding="utf-8") as f:
        polymer = {r["sheet_id"]: r["polymer"] for r in csv.DictReader(f)}
    labels = {}
    with open(SHEETS / "labels.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            labels[(r["sheet_id"], r["property"])] = label_view(r)
    text = {s: squash((SHEETS / "text" / f"{s}.txt").read_text(encoding="utf-8")) for s in polymer}

    runs = defaultdict(dict)                      # (model, sheet) -> run -> parsed answer
    failed = 0
    with open(SHEETS / "extractions.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("mock"):
                continue
            if r.get("parsed"):
                runs[(r["model"], r["sheet_id"])][r["run"]] = r["parsed"]   # later retry overwrites earlier
            else:
                failed += 1
    models = sorted({m for m, _ in runs})
    print(f"loaded {sum(len(v) for v in runs.values())} good answers; {failed} failed attempts ignored\n")

    cells = []
    for m in models:
        for sheet in sorted(polymer):
            answers = runs.get((m, sheet), {})
            if not answers:
                continue
            for prop in PROPS[polymer[sheet]]:
                lab = labels.get((sheet, prop))
                if lab is None:
                    continue                        # property not labelled for this sheet
                views = {k: answer_view(d, prop) for k, d in answers.items()}
                sigs = Counter(signature(v) for v in views.values())
                top_sig, top_n = sigs.most_common(1)[0]
                rep = next(v for v in views.values() if signature(v) == top_sig)
                outcome, vok, sok = judge(lab, rep, prop)
                ev = [v["evidence"] for v in views.values() if v["shape"] is not None and v["evidence"]]
                grounded = (sum(squash(e) in text[sheet] for e in ev) / len(ev)) if ev else None
                cells.append(dict(model=m, sheet_id=sheet, property=prop, label_status=lab["status"],
                                  n_runs=len(views), unanimous=(len(sigs) == 1), majority=top_sig,
                                  outcome=outcome, value_ok=vok, strict_ok=sok, grounded=grounded,
                                  label=str(lab["shape"]) + (f" @{lab['temp']}C/{lab['load']}kg" if prop == "melt_flow" else ""),
                                  answer=str(rep["shape"]) + (f" @{rep['temp']}C/{rep['load']}kg" if prop == "melt_flow" else "")))

    with open(SHEETS / "scores_cells.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cells[0].keys())
        w.writeheader()
        w.writerows(cells)

    for m in models:
        mc = [c for c in cells if c["model"] == m]
        print("=" * 78 + f"\nMODEL {m}   ({len(mc)} sheet x property cells, majority of runs)")
        stated = [c for c in mc if c["label_status"] == "stated"]
        print("\n1. Accuracy where the sheet states the property")
        print(f"   {'property':22s}{'cells':>6s}{'value ok':>10s}{'strict ok':>11s}{'missed':>8s}")
        for prop in sorted({c["property"] for c in stated}):
            pc = [c for c in stated if c["property"] == prop]
            print(f"   {prop:22s}{len(pc):6d}{sum(bool(c['value_ok']) for c in pc):10d}"
                  f"{sum(bool(c['strict_ok']) for c in pc):11d}{sum(c['outcome'] == 'missed' for c in pc):8d}")
        print(f"   {'ALL':22s}{len(stated):6d}{sum(bool(c['value_ok']) for c in stated):10d}"
              f"{sum(bool(c['strict_ok']) for c in stated):11d}{sum(c['outcome'] == 'missed' for c in stated):8d}")
        ab = [c for c in mc if c["label_status"] == "absent"]
        print(f"\n2. Hallucination: absent properties given a value: "
              f"{sum(c['outcome'] == 'hallucinated' for c in ab)} of {len(ab)}")
        tr = [c for c in mc if c["label_status"] == "unit_error"]
        print(f"3. Impossible-unit traps answered null (good): {sum(c['outcome'] == 'trap_ok' for c in tr)} of {len(tr)}")
        g = [c["grounded"] for c in mc if c["grounded"] is not None]
        print(f"4. Evidence quote found in the datasheet text: {sum(g) / len(g):.1%} (mean over {len(g)} answered cells)")
        print("\n5. Do agreeing runs predict a correct answer? (stated cells, strict match)")
        for name, grp in (("runs unanimous", [c for c in stated if c["unanimous"]]),
                          ("runs disagree", [c for c in stated if not c["unanimous"]])):
            ok = sum(bool(c["strict_ok"]) for c in grp)
            print(f"   {name:15s}: {ok:3d} of {len(grp):3d} correct" + (f"  ({ok / len(grp):.0%})" if grp else ""))
        print("\n   Mistakes (stated cells whose majority answer is not strictly right):")
        for c in stated:
            if not c["strict_ok"]:
                print(f"   - {c['sheet_id']:10s} {c['property']:20s} label {c['label']}  got {c['answer']}  [{'agree' if c['unanimous'] else 'runs differ'}]")
        for c in ab + tr:
            if c["outcome"] in ("hallucinated", "trap_fail"):
                print(f"   - {c['sheet_id']:10s} {c['property']:20s} {c['label_status']} -> {c['outcome']}: got {c['answer']}")
    print(f"\ncell-level results written to {SHEETS / 'scores_cells.csv'}")


if __name__ == "__main__":
    main()
