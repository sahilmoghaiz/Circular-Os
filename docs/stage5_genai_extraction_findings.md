# Stage 5 findings: extracting material properties from real datasheets

Status: pilot results, 14 Dec 2026. Numbers below are copied from the scripts' output on the project owner's machine
(`pipeline/genai/score_extractions.py`, `uncertainty_features.py`, `declared_gap.py`). Nothing here is a final claim.

## Setup
- 12 real, publicly available recycled-plastic documents (HDPE 4, PP 5, PET 3 incl. a 9-product catalogue split into
  9 units) -> **21 scoring units**, 97 sheet x property cells per model (65 stated, 30 absent, 2 impossible-unit traps).
  5 more links failed to download and are not used. The PDFs are not redistributed; `data/datasheets/manifest.csv` lists sources.
- Answer key (`labels.csv`) written by Claude, **not independently verified by a person**. Two cells are disputed
  (PET-06 and PP-03 contamination: both models counted "fines" / "ash as filler" as contamination).
- Extractors: Amazon Nova Lite and Nova 2 Lite on Bedrock (eu-west-3), 3 runs per unit at temperature 0.5, prompt v1 frozen
  before scoring. Claude models were not available on the account, so no Claude model was graded against Claude-written labels.
- About 180k tokens in total; actual AWS spend not yet checked (billing lags).

## Extraction accuracy (majority of 3 runs)
| | Nova Lite | Nova 2 Lite |
|---|---|---|
| stated values right (value / strict incl. qualifier+conditions) | 61 / 59 of 65 | 57 / 56 of 65 |
| absent properties given a value | 5 of 30 | 2 of 30 |
| impossible-unit traps answered null | 0 of 2 | 1 of 2 |
| evidence quote found in the datasheet text | 94% | 100% |

The models fail differently. Nova Lite: unconverted kg/m3 (4 cells) and "5,00 kg" read as 5000 kg (2 cells).
Nova 2 Lite: ppm -> % off by 10x on 7 VANDEN cells, "2,5 +/- 0,5" read as 1.5-3.5, ">" read as a maximum.

## Uncertainty signals (which errors do they catch?)
Errors per model: Nova Lite 13, Nova 2 Lite 12 (of 97 cells).
- Run disagreement: catches 3 of 13 / 3 of 12. Most errors are the SAME wrong answer in all 3 runs (systematic).
- Implausible value or load (physical bounds): 6 of 13 / 0 of 12, zero false alarms. Works only for impossible values; 10x slips look plausible.
- Evidence quote missing, model's own unit flag: 4 of 13 each for Nova Lite, 0-1 of 12 for Nova 2 Lite; several false alarms.
- **Cross-model disagreement:** of 97 cells, 76 both right, 2 both wrong (PET-05 density trap; PET-06 contamination, disputed),
  19 differ. 21 cells have an error in at least one model; disagreement flags 19 of them (90%) by reviewing 20% of cells.
  Note: "differ => at least one wrong" is close to automatic; the informative number is the 90% recall.

## Declared-vs-datasheet gap (semi-synthetic)
Declared values are INVENTED from the labels (seed 42; 65 declarations, 25 conflicts, conflicts 1.5-3x outside the bound).
Naive decisions: Nova 2 Lite 62 right / 3 wrong, Nova Lite 63 right / 2 wrong. With uncertainty flags: 0 wrong automatic
decisions, but 15 (23%) / 23 (35%) cells sent to a person. Every wrong naive call carried a flag. Safety, not efficiency.

## Limits to state in any paper
- Small (21 units, 97 cells, ~21 error cells), one vendor family, pilot only; the check set was designed AFTER seeing errors,
  so results are optimistic until repeated on held-out datasheets.
- Answer key unverified by a human; two disputed cells.
- The declared side of the gap experiment is simulated; the conflict sizes are generous.
- To our knowledge no standard benchmark exists for this task; we make no claim about novelty beyond this pilot.
