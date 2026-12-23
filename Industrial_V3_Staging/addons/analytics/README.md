# SEIYTRON analytics add-on — offline staged, read-only

This module is the proposed evidence-based analytics and deterministic diagnostic layer. It **does not connect to or write to a PLC, release a batch, initiate a shipment, prescribe control changes or assert real manufacturing quality**. It reuses the canonical staged `operations.py` tag definitions and the existing historical native IDE trace. No package installation or network dependencies. Python 3.10+ standard library only.

## What's included

| Feature | Output | Evidence limits |
|---|---|---|
| Historical recipe profiles | Actual sampled per-phase ranges and normalized observed spans, terminal values and SHA-256 | One native simulator run per recipe. Not a statistical golden envelope or specification. |
| Current snapshot comparison | Same recipe/state only; above/within/below *observed* reference range and signed outside-distance | Matching state matters; one snapshot cannot establish phase progress. Stale, malformed, wrong source, absent recipe/phase returns unknown and no comparison. |
| Recorded phase shape | Five relative progress points (0, .25, .5, .75, 1) linearly interpolated separately over each **observed** phase span | Requires contiguous unique phase, current-quality-at-capture samples and observed adjacent state boundaries. No inferred boundary, missing phase, duration transfer or control limit. Count interpolation is a shape approximation, not an observed count. |
| Sampling coverage | GOOD/bad samples; intervals between GOOD endpoints at ≤3 s wall gap; missing active phases; unassigned transition intervals; lower-bound same-phase dwell in simulator seconds | Coverage proxy, not proof of execution between samples. The largest measured same-phase lower bound is a candidate only, not a proven bottleneck. |
| Production energy & throughput | Terminal recorded model kWh/count/time/mass error and conditional model kWh/unit & units per simulator hour | Derived rate requires ledger-observed start, completed terminal, recipe lock, no evidence gaps/faults/abort/contradiction, model volume/count reconciliation and denominator >0. Still not a regulatory release. No OEE, since rated rate/availability/quality denominators are not validated. |
| Fault/event explanation | Active versus latched known bit meanings, unknown-bit masks, acknowledgment and permit; immutable ledger event IDs/details | No bit is causal proof, safety authorization, maintenance prescription or predictive AI. No fault bits observed is not a safety claim. Non-current or malformed data cannot produce a current diagnosis. |

## Existing historical source evidence (no new live tests)
The source is `reference/Native_Operational_Trace.csv` from the earlier native CODESYS IDE demo. Verified again by test:

| Recipe | Samples | Observed terminal units | Missing active phases |
|---|---:|---:|---|
| 1 | 37 | 40 | CHARGE_A |
| 2 | 69 | 80 | none |
| 3 | 103 | 120 | PRECHECK |

Total **209 recorded samples**, **3 historical runs**; these are software simulation evidence only. The missing phase may not have been sampled, not evidence that the PLC failed to execute it. The native historic CSV lacks live run ID/heartbeat/quality and cannot support live provenance, QA, timing comparison, statistical uncertainty or predictive accuracy.

## CLI (from extracted staging root)
```powershell
python addons/analytics/analytics.py reference-summary
python -m unittest discover -s addons/analytics/tests -v
# The following require real files (examples only):
python addons/analytics/analytics.py snapshot current-normalized.json --mode PLC_BRIDGE
python addons/analytics/analytics.py ledger demo-live.sqlite ACTUAL-RUNTIME-ID 1 --mode PLC_BRIDGE
```
`snapshot` takes the exact *normalized* record schema in core `operations.py`, not a raw bridge payload. Normalize using actual tag_map and verified bridge snapshot, then pass capture epoch ms, explicit source, quality and proven runtime ID. Default current time uses the PC clock. A timestamp > current time is rejected conservatively; >3 seconds old or non-GOOD is stale/invalid. Do not change source labels or reset timestamps to make stale data current.

`ledger` opens the existing DB with SQLite `mode=ro`, `PRAGMA query_only=ON`, and a read transaction; no new DB is created. It verifies existing source mode, per-row fingerprint and identity. This only detects evidence inconsistency; plain SHA-256 cannot establish authenticity against intentional forgery. File and runtime provenance must be independently verified. Test fixtures use a separate explicit `SYNTHETIC_FIXTURE` database and may not masquerade as PLC data. Historical batch records are evaluated as recorded (capture-time quality), never presented as current.

## Integration calls for V2/V3 adapter
```python
from addons.analytics.analytics import load_reference, compare_snapshot, explain_fault, read_ledger, analyze_batch

reference = load_reference() # load from the packaged actual historical CSV
# normalized_snapshot must be from the verified same-runtime bridge
now_ms = ...  # actual collector PC epoch milliseconds
comparison = compare_snapshot(reference, normalized_snapshot,
                              now_ms=now_ms, expected_mode="PLC_BRIDGE")
diagnosis = explain_fault(normalized_snapshot,
                          now_ms=now_ms, expected_mode="PLC_BRIDGE")
# Present as a read-only panel: expose status + quality/time/source and no independent plant model.
samples, events = read_ledger("demo-live.sqlite", run_id=actual_id,
                              batch_id=actual_batch, expected_mode="PLC_BRIDGE")
historical_annotation = analyze_batch(reference, samples, events=events,
                                     expected_mode="PLC_BRIDGE")
```

A `reference-summary` is a compact read-only JSON report. Reference comparisons use integer recipe/state keys from `load_reference()`; don't deserialize this compact summary as a full trajectory validator. The report has no recommended control actions and must not call the PLC command route, authenticate or bypass a runtime. Record `NO_EVIDENCE`, `NO_PHASE_REFERENCE`, `STALE_OR_INVALID` and other explicit unknown states rather than zero-filling.

## Verification and pending gates
- Executed 43 offline unit/integration tests; see `TEST_RESULTS.txt`. The fixture tests use clearly synthetic records. Historical tests verify the unchanged actual CSV, 209 sample count, final 40/80/120 units, known missing phases and hash. CLI and SQLite read-only/no-create tests passed.
- No PC machine/PLC, native HMI-to-browser, live tag quality, same-runtime identity or actual batch ingestion was exercised by this add-on. Tomorrow first verify the real V2 bridge and source/time identity; then feed actual captured samples and display read-only panels. This packet does not establish verified live analytics.
- No adaptive control, automatic release, external IoT integration, real drug formulation, real deployment, AI model or unsupported predictive metrics are provided. A predictive model needs repeated measured, independently held-out batches and appropriate evaluation, not this one trace per recipe.

## Future statistical model readiness
model_readiness.py is a deterministic data sufficiency and whole-runtime train/holdout split gate, not a fitted model. It refuses inadequate normal/fault data, missing witnessed scenario labels, duplicates and cross-source mixing. Tests are synthetic. The three historical traces are insufficient and lack runtime IDs; no predictor was trained. Any actual model will require independently recorded repeated batches and evaluation.
