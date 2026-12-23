"""Read-only training analytics; no PLC writes, no predictive model, no QA verdict.

The prior native trace has one observed run per recipe. Reference comparisons
are descriptive, never specifications, control limits, or probabilities.
"""
from __future__ import annotations
import argparse
import bisect
import csv
import hashlib
import json
import math
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Iterable, Mapping

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from operations import (STATES, DEMO_RECIPES, FAULT_BITS, MAX_GAP_MS,
                        EvidenceError, validate, digest, valid_id)

REFERENCE_FILE = ROOT / "reference" / "Native_Operational_Trace.csv"
PHASES = tuple(range(10, 101, 10))
REFERENCE_FIELDS = ("wall_seconds", "recipe", "state", "reactor_L", "holding_L",
                    "temp_C", "filled_units", "input_L", "mass_error_L", "energy_kWh")
COMPARE_FIELDS = ("reactor_L", "holding_L", "temp_C", "filled_units", "input_L",
                  "mass_error_L", "energy_kWh")
QUALIFICATION = ("One earlier accelerated native IDE observation per recipe; "
                 "sampled ranges and phase-relative trajectories are descriptive, "
                 "not a process specification, tolerance, statistical golden batch, "
                 "pharmaceutical quality measurement or model confidence interval.")


def _profile(rows, clock_field):
    if not rows:
        raise EvidenceError("Empty phase")
    times = [r[clock_field] for r in rows]
    first, last = times[0], times[-1]
    span = last - first
    progress = [(t - first) / span for t in times] if len(rows) > 1 and span > 0 else None
    stats = {}
    for field in COMPARE_FIELDS:
        values = [r[field] for r in rows]
        stats[field] = {"observed_min": min(values), "observed_max": max(values),
                        "first": values[0], "last": values[-1]}
    return {"state": STATES[rows[0]["state"]], "sample_count": len(rows),
            "first_observed": first, "last_observed": last,
            "observed_span": span, "progress": progress,
            "ranges": stats,
            "values": {f: [r[f] for r in rows] for f in COMPARE_FIELDS}}


def load_reference(path=REFERENCE_FILE):
    """Load historical CSV exactly; reject ambiguous recipe repeats or errors.

    One contiguous, terminal-complete run per recipe is required. Missing phases
    are retained as missing, not imputed. Clock is observed wall seconds.
    """
    path = Path(path)
    data = defaultdict(list)
    last_time = -math.inf
    seen = set()
    current = None
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != REFERENCE_FIELDS:
            raise EvidenceError("Unexpected historical trace columns")
        for row in reader:
            try:
                if set(row) != set(REFERENCE_FIELDS) or any(v is None for v in row.values()):
                    raise ValueError
                row = {k: float(v) for k, v in row.items()}
                if any(not math.isfinite(v) for v in row.values()):
                    raise ValueError
                for k in ("recipe", "state", "filled_units"):
                    if row[k] != int(row[k]):
                        raise ValueError
                    row[k] = int(row[k])
                if (row["recipe"] not in DEMO_RECIPES or row["state"] not in PHASES + (110,)
                        or row["wall_seconds"] <= last_time or row["wall_seconds"] < 0
                        or not 0 <= row["filled_units"] <= 120
                        or any(row[k] < 0 for k in ("reactor_L","holding_L","input_L","energy_kWh"))):
                    raise ValueError
            except (ValueError, TypeError, OverflowError):
                raise EvidenceError("Invalid historical row") from None
            last_time = row["wall_seconds"]
            recipe = row["recipe"]
            if recipe != current:
                if recipe in seen:
                    raise EvidenceError("Ambiguous repeated recipe; no historical run identity")
                seen.add(recipe)
                current = recipe
            if data[recipe] and row["state"] < data[recipe][-1]["state"]:
                raise EvidenceError("Historical state chronology regressed")
            if data[recipe] and data[recipe][-1]["state"] == 110:
                raise EvidenceError("Multiple historical terminal observations without run identity")
            data[recipe].append(row)
    if not data:
        raise EvidenceError("Empty historical trace")
    result = {}
    for recipe, rows in data.items():
        expected = DEMO_RECIPES[recipe]
        if (rows[-1]["state"] != 110 or rows[-1]["filled_units"] != 2*expected
                or abs(rows[-1]["input_L"]-expected) > 0.05
                or abs(rows[-1]["mass_error_L"]) > 0.05):
            raise EvidenceError("Historical terminal did not match known native demo result")
        groups = defaultdict(list)
        for row in rows:
            groups[row["state"]].append(row)
        result[recipe] = {"samples": len(rows), "terminal": dict(rows[-1]),
                          "phase_missing": [STATES[x] for x in PHASES if x not in groups],
                          "phases": {state: _profile(group, "wall_seconds")
                                     for state, group in groups.items()}}
    return {"source": "HISTORICAL_NATIVE_IDE_TRACE", "source_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
            "qualification":QUALIFICATION, "total_samples":sum(len(x) for x in data.values()),
            "clock":"observed wall seconds (accelerated simulator; not compared to live wall duration)",
            "recipes": result}


def _live_status(snapshot, *, now_ms, expected_mode):
    """Validate exact staged tag schema and explicit source, fail closed."""
    if expected_mode not in ("PLC_BRIDGE", "SYNTHETIC_FIXTURE"):
        return "UNKNOWN_MODE"
    if not isinstance(snapshot, Mapping):
        return "MALFORMED"
    try:
        # Validation as-of capture checks the full schema without treating an old
        # recorded sample as malformed. Freshness is a separate condition.
        capture = snapshot.get("captured_ms")
        if type(capture) is not int or type(now_ms) is not int:
            return "MALFORMED"
        validate(snapshot, expected_mode, capture)
    except (EvidenceError, ValueError, TypeError, KeyError, OverflowError):
        return "MALFORMED"
    if capture > now_ms:
        return "FUTURE_DATED"
    if snapshot["quality"] != "GOOD" or now_ms-capture > MAX_GAP_MS:
        return "STALE_OR_INVALID"
    return "OBSERVED"


def _outside(current, lo, hi):
    if current < lo:
        return "BELOW_OBSERVED_RANGE", current-lo
    if current > hi:
        return "ABOVE_OBSERVED_RANGE", current-hi
    return "WITHIN_OBSERVED_RANGE", 0.0


def compare_snapshot(reference, snapshot, *, now_ms=None, expected_mode):
    """Current state-matched comparison. No elapsed phase inference or threshold.

    Only the explicitly accepted source and current GOOD capture are used. A
    non-current capture returns unknown, not a comparison; historical analysis
    must instead use analyze_batch() with recorded samples.
    """
    now_ms = int(time.time()*1000) if now_ms is None else now_ms
    status = _live_status(snapshot, now_ms=now_ms, expected_mode=expected_mode)
    base = {"status":status, "qualification":QUALIFICATION, "comparison":None,
            "reference_source_sha256":reference.get("source_sha256"),
            "source_mode":expected_mode, "authorization":"READ_ONLY"}
    if status != "OBSERVED":
        return base
    base.update({"state":STATES[snapshot["state"]], "run_id":snapshot["run_id"],
                 "batch_id":snapshot["batch_id"], "heartbeat":snapshot["heartbeat"],
                 "captured_ms":snapshot["captured_ms"]})
    profile = reference.get("recipes", {}).get(snapshot["recipe"])
    if profile is None:
        base["status"] = "NO_RECIPE_REFERENCE"
        return base
    phase = profile["phases"].get(snapshot["state"])
    if phase is None:
        base["status"] = "NO_PHASE_REFERENCE"
        return base
    comparison = {}
    for field, observed in phase["ranges"].items():
        actual = snapshot[field]
        klass, signed_distance = _outside(actual, observed["observed_min"], observed["observed_max"])
        comparison[field] = {"observed":actual, "reference_min":observed["observed_min"],
                             "reference_max":observed["observed_max"],
                             "descriptive_relation":klass, "outside_distance":signed_distance}
    base["comparison"] = comparison
    base["reference_samples_in_phase"] = phase["sample_count"]
    base["status"] = "DESCRIPTIVE_COMPARISON"
    return base


def explain_fault(snapshot, *, now_ms=None, expected_mode):
    """Explain observed current bits, never inferred root cause or safety advice."""
    now_ms = int(time.time()*1000) if now_ms is None else now_ms
    status = _live_status(snapshot, now_ms=now_ms, expected_mode=expected_mode)
    out = {"status":status,"active":[],"latched":[],"unknown_active_mask":None,
           "unknown_latched_mask":None,"permit":None,"acknowledged":None,
           "qualification":"Read-only observed fault masks; not a root-cause proof or authority to act.",
           "source_mode": expected_mode}
    if status != "OBSERVED":
        return out
    known_mask = sum(FAULT_BITS)
    for field, key in (("active","fault_active"), ("latched","fault_latched")):
        mask = snapshot[key]
        out[field] = [{"bit":bit,"observed_meaning":meaning} for bit, meaning in FAULT_BITS.items() if mask&bit]
        out["unknown_"+field+"_mask"] = mask & ~known_mask
    out.update({"state":STATES[snapshot["state"]], "permit":snapshot["permit"],
                "acknowledged":snapshot["ack"], "heartbeat":snapshot["heartbeat"],
                "captured_ms":snapshot["captured_ms"], "run_id":snapshot["run_id"],
                "batch_id":snapshot["batch_id"]})
    out["status"] = "OBSERVED_MASKS" if snapshot["fault_active"] or snapshot["fault_latched"] else "NO_FAULT_BITS_OBSERVED"
    return out


def _interpolate(x, y, q):
    # Called only with observed progress arrays and >=2 distinct points.
    if q < x[0] or q > x[-1]:
        raise EvidenceError("No interpolation outside observed phase")
    i = bisect.bisect_left(x, q)
    if i == 0:
        return y[0]
    if x[i] == q:
        return y[i]
    lo, hi = i-1, i
    return y[lo]+(y[hi]-y[lo])*(q-x[lo])/(x[hi]-x[lo])


def _aligned(live_rows, ref_phase):
    """Completed, contiguous observed phase only. Shape alignment not timing proof."""
    if not ref_phase or ref_phase["progress"] is None or len(live_rows)<2:
        return {"status":"INSUFFICIENT_OBSERVED_PHASE_SAMPLES", "fields":None}
    # Live sim clock may be flat during pause or repeat between observations.
    if any(b["sim_sec"] <= a["sim_sec"] for a,b in zip(live_rows,live_rows[1:])):
        return {"status":"NON_INCREASING_SIM_CLOCK","fields":None}
    live = _profile(live_rows, "sim_sec")
    if live["progress"] is None:
        return {"status":"INSUFFICIENT_OBSERVED_PHASE_SAMPLES", "fields":None}
    q = [0.,.25,.5,.75,1.]
    fields = {}
    for field in COMPARE_FIELDS:
        ref = [_interpolate(ref_phase["progress"],ref_phase["values"][field],x) for x in q]
        current = [_interpolate(live["progress"],live["values"][field],x) for x in q]
        # Interpolation of integer count is shape-only; points are explicitly estimates.
        delta = [a-b for a,b in zip(current,ref)]
        fields[field] = {"reference_interpolated":ref,"observed_interpolated":current,
                         "signed_delta":delta, "mean_absolute_difference":sum(abs(x) for x in delta)/len(delta)}
    return {"status":"DESCRIPTIVE_ALIGNED_SHAPE","relative_progress":q,"fields":fields,
            "live_sample_count":len(live_rows),"reference_sample_count":ref_phase["sample_count"],
            "qualification":"Interpolated endpoints over each observed phase span, not exact phase duration; no statistical drift limit."}


def _event_explanation(event, identity):
    if not isinstance(event, Mapping):
        raise EvidenceError("Malformed ledger event")
    if (event.get("run_id"),event.get("batch_id")) != identity:
        raise EvidenceError("Mixed-identity ledger event")
    detail = event.get("detail")
    if not isinstance(detail, Mapping) or type(event.get("id")) is not int or type(event.get("at_ms")) is not int:
        raise EvidenceError("Malformed ledger event detail")
    kind = event.get("kind")
    notes = {
        "BATCH_OBSERVED":"Ledger observed this batch identity; start verification is recorded separately.",
        "STATE":"Ledger recorded an observed PLC state transition, not an inferred intermediate phase.",
        "EVIDENCE_GAP":"Ledger flagged missing, stale, unlocked or inconsistent evidence.",
        "ALARM_OBSERVATION":"Ledger recorded active/latched masks and acknowledgement, not a proven fault cause.",
        "TERMINAL":"Ledger stored terminal evidence and eligibility issues; not automatic QA release.",
        "TERMINAL_CONTRADICTION":"Ledger recorded conflicting later terminal values; investigate evidence.",
        "SIMULATED_QA_RELEASE":"Training-only reviewer action; not a regulated release.",
        "SIMULATED_DISPATCH":"Fictional stock allocation, not real shipment."
    }
    out = {"id":event["id"],"at_ms":event["at_ms"],"kind":kind,
           "description":notes.get(kind,"Unrecognized event type; interpretation unavailable."),
           "observed_detail":dict(detail)}
    if kind == "ALARM_OBSERVATION":
        for k in ("active","latched"):
            mask=detail.get(k)
            if type(mask) is int and 0 <= mask <= 2**32-1:
                out[k+"_meanings"] = [v for bit,v in FAULT_BITS.items() if mask&bit]
                out[k+"_unknown_bits"] = mask&~sum(FAULT_BITS)
            else:
                out[k+"_meanings"] = None
                out[k+"_unknown_bits"] = None
    return out


def analyze_batch(reference, snapshots: Iterable[Mapping], *, expected_mode, events=()):
    """Analyze a recorded same-identity sample sequence; no dependence on wall-clock now.

    Samples are validated at their capture timestamp. Historical records are not
    represented as live. Reject mixed identities/chronology; leave missing or bad
    intervals unknown. All computations are evidence annotations, not QA gates.
    """
    rows = list(snapshots)
    if not rows:
        return {"status":"NO_EVIDENCE","source_mode":expected_mode,"coverage":None,
                "model_metrics":None,"phase_alignment":{},"events":[]}
    if expected_mode not in ("PLC_BRIDGE","SYNTHETIC_FIXTURE"):
        raise EvidenceError("Explicit recorded source mode required")
    for s in rows:
        if not isinstance(s, Mapping) or type(s.get("captured_ms")) is not int:
            raise EvidenceError("Malformed recorded sample")
        validate(s, expected_mode, s["captured_ms"])
    identity = rows[0]["run_id"], rows[0]["batch_id"]
    if identity[1] < 1:
        raise EvidenceError("Batch identity required, not IDLE-only stream")
    recipe=rows[0]["recipe"]
    if any((r["run_id"],r["batch_id"])!=identity or r["recipe"]!=recipe
           or r["state"] == 0 for r in rows):
        raise EvidenceError("Mixed batch/recipe or IDLE data")
    if any(b["captured_ms"] <= a["captured_ms"] or b["heartbeat"] <= a["heartbeat"]
           or b["sim_sec"] < a["sim_sec"] for a,b in zip(rows,rows[1:])):
        raise EvidenceError("Non-increasing recorded identity or clock")
    good=[s for s in rows if s["quality"]=="GOOD"]
    phases_seen={r["state"] for r in good if r["state"] in PHASES}
    gap_intervals=0
    transition_intervals=0
    covered_wall_ms=0
    dwell=defaultdict(float)
    for a,b in zip(rows,rows[1:]):
        delta=b["captured_ms"]-a["captured_ms"]
        if delta > MAX_GAP_MS or a["quality"]!="GOOD" or b["quality"]!="GOOD":
            gap_intervals+=1
            continue
        covered_wall_ms+=delta
        if a["state"] != b["state"]:
            transition_intervals+=1
            continue
        if a["state"] in PHASES:
            dwell[a["state"]]+=b["sim_sec"]-a["sim_sec"]
    elapsed=rows[-1]["captured_ms"]-rows[0]["captured_ms"]
    largest=max(dwell.values(),default=0.)
    candidates=[STATES[k] for k,v in sorted(dwell.items()) if v==largest and largest>0]
    coverage={"sample_count":len(rows),"good_sample_count":len(good),
              "bad_sample_count":len(rows)-len(good),"gapped_or_bad_intervals":gap_intervals,
              "unassigned_transition_intervals":transition_intervals,
              "sample_intervals_at_most_3s_good_wall_fraction":covered_wall_ms/elapsed if elapsed else None,
              "observed_active_phase_count":len(phases_seen),"expected_active_phase_count":len(PHASES),
              "missing_active_phases":[STATES[k] for k in PHASES if k not in phases_seen],
              "qualification":"Sampling evidence, not Proof of full execution or process OEE. Transition intervals not assigned.",
              "largest_observed_same_phase_sim_sec":largest if candidates else None,
              "largest_observed_dwell_candidates":candidates,
              "same_phase_observed_lower_bounds_sim_sec":{STATES[k]:v for k,v in sorted(dwell.items())}}
    terminals=[r for r in rows if r["state"] in (110,900,990)]
    terminal=terminals[0] if terminals else None
    terminal_good=bool(terminal and terminal["quality"]=="GOOD")
    complete=bool(terminal_good and terminal["state"]==110 and terminal["batch_complete"])
    conflict=bool(terminal and any(r["state"]==terminal["state"] and
        any(r[k]!=terminal[k] for k in ("recipe","filled_units","input_L","filled_L","mass_error_L"))
        for r in terminals[1:]))
    no_fault=not any(r["fault_latched"] or r["fault_active"] or r["state"] in (900,990) for r in rows)
    event_rows=[_event_explanation(e, identity) for e in events]
    gap_events=any(e["kind"] in ("EVIDENCE_GAP","TERMINAL_CONTRADICTION") for e in event_rows)
    evidence_start=any(e["kind"]=="BATCH_OBSERVED" and e["observed_detail"].get("start_verified") is True for e in event_rows)
    recipe_consistency=all(r["recipe_locked"] for r in rows)
    expected_l=DEMO_RECIPES.get(recipe)
    terminal_reconciled=False
    if terminal_good and expected_l:
        calculated_mass_error=terminal["input_L"]-sum(terminal[k] for k in ("filled_L","reactor_L","holding_L","waste_L"))
        terminal_reconciled=bool(terminal["filled_units"]==expected_l*2
            and abs(terminal["input_L"]-expected_l)<=.05
            and abs(terminal["filled_L"]-expected_l)<=.05
            and max(terminal["reactor_L"],terminal["holding_L"],terminal["waste_L"])<=.05
            and abs(terminal["mass_error_L"])<=.05 and abs(calculated_mass_error)<=.05
            and abs(calculated_mass_error-terminal["mass_error_L"])<=.05)
    denominator_ok=bool(complete and not conflict and no_fault and not gap_intervals
                        and len(good)==len(rows) and recipe_consistency and not gap_events
                        and evidence_start and terminal_reconciled)
    metrics={"status":"OBSERVED_COMPLETE_WITH_CONTIGUOUS_LEDGER_EVIDENCE" if denominator_ok else "INCOMPLETE_OR_UNVERIFIED",
             "terminal_state":STATES[terminal["state"]] if terminal else None,
             "reported_model_energy_kWh":terminal["energy_kWh"] if terminal_good and not conflict else None,
             "reported_filled_units":terminal["filled_units"] if terminal_good and not conflict else None,
             "reported_batch_sim_sec":terminal["batch_sec"] if terminal_good and not conflict else None,
             "reported_mass_error_L":terminal["mass_error_L"] if terminal_good and not conflict else None,
             "units_per_sim_hour":None,"model_kWh_per_unit":None,
             "oee":None,"oee_reason":"No validated rated rate, availability denominator or physical quality data.",
             "start_verified_in_ledger":evidence_start,"terminal_conflict":conflict,
             "terminal_demo_quantities_reconciled":terminal_reconciled,
             "qualification":"Model-derived quantities, not real production measurements; metrics never imply QA disposition."}
    if denominator_ok:
        if terminal["batch_sec"]>0:
            metrics["units_per_sim_hour"]=terminal["filled_units"]*3600/terminal["batch_sec"]
        if terminal["filled_units"]>0:
            metrics["model_kWh_per_unit"]=terminal["energy_kWh"]/terminal["filled_units"]
    profile=reference.get("recipes",{}).get(recipe)
    groups=defaultdict(list)
    for r in rows:
        groups[r["state"]].append(r)
    alignment={}
    for phase in PHASES:
        observed=groups[phase]
        ref=profile["phases"].get(phase) if profile else None
        if not observed:
            alignment[STATES[phase]]={"status":"NO_OBSERVED_PHASE","fields":None}
            continue
        if not ref:
            alignment[STATES[phase]]={"status":"NO_PHASE_REFERENCE","fields":None}
            continue
        # Only one contiguous occurrence, bounded by adjacent observed transitions;
        # missing start/end, pauses or gaps are not patched by interpolation.
        indexes=[i for i,r in enumerate(rows) if r["state"]==phase]
        a,b=indexes[0],indexes[-1]
        segment=rows[max(0,a-1):min(len(rows),b+2)]
        if (a==0 or b==len(rows)-1 or len(indexes)!=b-a+1
                or any(r["quality"]!="GOOD" for r in segment)
                or any(y["captured_ms"]-x["captured_ms"]>MAX_GAP_MS for x,y in zip(segment,segment[1:]))
                or rows[a-1]["state"] not in (phase-10,)
                or rows[b+1]["state"] not in (phase+10,)):
            alignment[STATES[phase]]={"status":"PHASE_BOUNDARY_OR_EVIDENCE_UNKNOWN","fields":None}
            continue
        alignment[STATES[phase]]=_aligned(observed,ref)
    out={"status":"RECORDED_ANALYSIS", "run_id":identity[0],"batch_id":identity[1],
         "recipe":recipe,"source_mode":expected_mode,"reference_source_sha256":reference.get("source_sha256"),
         "coverage":coverage,"model_metrics":metrics,"phase_alignment":alignment,"events":event_rows,
         "qualification":QUALIFICATION}
    return {**out,"analysis_sha256":digest(out)}


def read_ledger(db_path, *, run_id, batch_id, expected_mode):
    """Read existing local staging SQLite in mode=ro; no writes or file creation.

    Source metadata and stored observation fingerprints are checked. This detects
    inconsistency, not a maliciously forged database or authenticated PLC origin.
    """
    if not valid_id(run_id) or type(batch_id) is not int or batch_id<1:
        raise EvidenceError("Invalid runtime/batch identity")
    if expected_mode not in ("PLC_BRIDGE","SYNTHETIC_FIXTURE"):
        raise EvidenceError("Explicit recorded source mode required")
    p=Path(db_path).resolve()
    if not p.is_file(): raise EvidenceError("Ledger does not exist")
    db=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")  # consistent read of observations and events
        row=db.execute("SELECT value FROM metadata WHERE key='mode'").fetchone()
        if not row or row[0]!=expected_mode:
            raise EvidenceError("Ledger source mode mismatch")
        samples=[]
        for r in db.execute("SELECT * FROM samples WHERE run_id=? AND batch_id=? AND state<>0 ORDER BY heartbeat",(run_id,batch_id)):
            s=json.loads(r["payload"])
            if digest(s)!=r["fingerprint"] or any(s.get(k)!=r[k] for k in ("run_id","batch_id","heartbeat","captured_ms","state","quality")):
                raise EvidenceError("Stored evidence fingerprint or row mismatch")
            samples.append(s)
        events=[]
        for r in db.execute("SELECT * FROM events WHERE run_id=? AND batch_id=? ORDER BY id",(run_id,batch_id)):
            e=dict(r);e["detail"]=json.loads(e["detail"]);events.append(e)
        return samples,events
    except (sqlite3.Error,ValueError,TypeError,KeyError) as e:
        if isinstance(e,EvidenceError): raise
        raise EvidenceError("Ledger read failed: "+str(e)) from None
    finally:
        db.close()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference",default=str(REFERENCE_FILE))
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("reference-summary")
    s=sub.add_parser("snapshot");s.add_argument("json_file");s.add_argument("--mode",required=True,choices=("PLC_BRIDGE","SYNTHETIC_FIXTURE"))
    b=sub.add_parser("ledger");b.add_argument("db");b.add_argument("run_id");b.add_argument("batch_id",type=int);b.add_argument("--mode",required=True,choices=("PLC_BRIDGE","SYNTHETIC_FIXTURE"))
    args=p.parse_args(argv)
    try:
        reference=load_reference(args.reference)
        if args.command=="reference-summary":
            result={**reference,"recipes":{k:{**v,"phases": {i:{k2:v2 for k2,v2 in prof.items() if k2 not in ("progress","values")} for i,prof in v["phases"].items()}} for k,v in reference["recipes"].items()}}
        elif args.command=="snapshot":
            s=json.loads(Path(args.json_file).read_text(encoding="utf-8-sig"))
            now=int(time.time()*1000)
            result={"comparison":compare_snapshot(reference,s,now_ms=now,expected_mode=args.mode),
                    "diagnosis":explain_fault(s,now_ms=now,expected_mode=args.mode)}
        else:
            samples,events=read_ledger(args.db,run_id=args.run_id,batch_id=args.batch_id,expected_mode=args.mode)
            result=analyze_batch(reference,samples,events=events,expected_mode=args.mode)
        print(json.dumps(result,indent=2,allow_nan=False))
        return 0
    except (EvidenceError,OSError,ValueError,TypeError) as e:
        print("Analytics evidence error: "+str(e),file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
