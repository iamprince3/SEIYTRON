"""Read-only descriptive reference for the *historical native PLC trace*.

Not an online PLC connection, quality-release dataset, or statistical model.
"""
from __future__ import annotations
import csv, math, hashlib, statistics
from pathlib import Path
from collections import defaultdict
from operations import STATES, EvidenceError

FIELDS=("wall_seconds","recipe","state","reactor_L","holding_L","temp_C","filled_units","input_L","mass_error_L","energy_kWh")
def analyze(path):
    path=Path(path)
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=FIELDS: raise EvidenceError("Unexpected reference schema")
        runs=[]; cur=[]; last=-1
        for raw in reader:
            try: row={k:float(raw[k]) for k in FIELDS}
            except (ValueError,TypeError): raise EvidenceError("Invalid reference number") from None
            if any(not math.isfinite(v) for v in row.values()): raise EvidenceError("Invalid numeric evidence")
            if row["recipe"] not in (1,2,3) or row["state"] not in STATES or row["wall_seconds"]<=last:
                raise EvidenceError("Invalid recipe, state or chronology")
            last=row["wall_seconds"]
            for k in ("recipe","state","filled_units"):
                if row[k]!=int(row[k]):raise EvidenceError("Invalid discrete tag")
                row[k]=int(row[k])
            if cur and (row["recipe"]!=cur[-1]["recipe"] or cur[-1]["state"]==110):
                runs.append(cur);cur=[]
            cur.append(row)
        if cur:runs.append(cur)
    result=[]
    for data in runs:
        groups=defaultdict(list)
        for x in data: groups[x["state"]].append(x)
        phase={STATES[k]:{"samples":len(values),"first_wall_sec":values[0]["wall_seconds"],
                          "last_wall_sec":values[-1]["wall_seconds"],
                          "temperature_min_C":min(x["temp_C"] for x in values),
                          "temperature_max_C":max(x["temp_C"] for x in values)}
               for k,values in groups.items()}
        intervals=[b["wall_seconds"]-a["wall_seconds"] for a,b in zip(data,data[1:])]
        result.append({"recipe":data[0]["recipe"],"samples":len(data),
            "start_state":STATES[data[0]["state"]],"terminal_state":STATES[data[-1]["state"]],
            "observed_wall_interval_sec":round(data[-1]["wall_seconds"]-data[0]["wall_seconds"],3),
            "median_sample_interval_sec":round(statistics.median(intervals),3) if intervals else None,
            "max_sample_interval_sec":round(max(intervals),3) if intervals else None,
            "last_observed_total_units":data[-1]["filled_units"],"last_model_energy_kWh":data[-1]["energy_kWh"],
            "last_model_mass_error_L":data[-1]["mass_error_L"],"phase_observations":phase})
    return {"source":"HISTORICAL_NATIVE_IDE_TRACE","sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
            "qualification":"Descriptive replay only; no run IDs, heartbeat, live status, release or prediction evidence.",
            "rows":sum(len(r) for r in runs),"runs":result}
