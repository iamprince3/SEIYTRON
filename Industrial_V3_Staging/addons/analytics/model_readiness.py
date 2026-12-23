"""Offline validation protocol for a future statistical/ML model.
This is a data sufficiency/split gate, not a fitted model or predictor.
Historical traces with no native runtime identity are ineligible.
"""
from __future__ import annotations
import hashlib
from collections import Counter
from operations import EvidenceError,valid_id
def prepare_split(records,*,expected_mode,minimum_normal_per_recipe=20,minimum_fault_per_recipe=5):
    """One record per independently witnessed batch scenario; input must carry
    actual verified labels externally (the function cannot authenticate them).
    Leave entire runtime groups in train or holdout. No row/time random split."""
    if expected_mode not in {"PLC_BRIDGE","SYNTHETIC_FIXTURE"}:raise EvidenceError("Explicit source required")
    if minimum_normal_per_recipe<20 or minimum_fault_per_recipe<5:raise EvidenceError("Do not relax planned sufficiency gate")
    groups={};counts=Counter();seen=set()
    for r in records:
        if not isinstance(r,dict) or r.get("source_mode")!=expected_mode or r.get("label") not in {"NORMAL","FAULT"}:
            raise EvidenceError("Missing or incompatible source/label")
        run=r.get("run_id");batch=r.get("batch_id");recipe=r.get("recipe")
        if not valid_id(run) or type(batch) is not int or batch<1 or recipe not in (1,2,3) or type(recipe) is not int:
            raise EvidenceError("Missing observed batch identity")
        if r.get("verified_scenario_label") is not True or r.get("complete_observation") is not True:
            raise EvidenceError("Require witnessed scenario label and observation coverage")
        key=(run,batch)
        if key in seen:raise EvidenceError("Duplicate batch evidence")
        seen.add(key);counts[(recipe,r["label"])]+=1;groups.setdefault(run,[]).append(r)
    limits={(recipe,label):(minimum_normal_per_recipe if label=="NORMAL" else minimum_fault_per_recipe)
            for recipe in (1,2,3) for label in ("NORMAL","FAULT")}
    count_rows=[{"recipe":a,"label":b,"observed_batches":counts[a,b],"minimum":n} for (a,b),n in limits.items()]
    result={"source_mode":expected_mode,"model_fitted":False,"qualification":"Readiness protocol only; no predictive accuracy, independent origin verification required","counts":count_rows,"runtime_groups":len(groups)}
    if any(counts[k]<v for k,v in limits.items()):
        return {**result,"status":"INSUFFICIENT_DATA","train":[],"holdout":[]}
    # A deterministic hash split across entire runtimes, not time-adjacent rows.
    train=[];holdout=[]
    for run in sorted(groups):
        target=holdout if int(hashlib.sha256(run.encode()).hexdigest(),16)%5==0 else train
        target.extend({"run_id":r["run_id"],"batch_id":r["batch_id"],"recipe":r["recipe"],"label":r["label"]} for r in groups[run])
    train_counts=Counter((r["recipe"],r["label"]) for r in train)
    test_counts=Counter((r["recipe"],r["label"]) for r in holdout)
    if not all(train_counts[k]>0 and test_counts[k]>0 for k in limits):
        return {**result,"status":"INSUFFICIENT_GROUP_DIVERSITY","train":[],"holdout":[]}
    return {**result,"status":"SPLIT_READY_NOT_TRAINED","train":train,"holdout":holdout}
