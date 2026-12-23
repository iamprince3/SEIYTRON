# SEIYTRON MES, fictional shift roster, work-order and maintenance add-on

**Offline tested; not connected to native PLC. All personnel, shifts, work orders and maintenance are fictional training records.** No real drugs, ERP, HR, dispatch, maintenance action or GMP qualification. No dependency beyond Python stdlib. No PLC commands. This is a SQLite add-on to the **existing** Operations Ledger, not another simulator. Existing production, QA and inventory tables are read for evidence and never altered by this package. The add-on's own tables all begin `mes_`.

## Verify

From staging root (next to `operations.py`):

```powershell
python -m unittest discover -s addons/mes/tests -v
python -m addons.mes fixture-demo
```

The latter builds a disposable synthetic planning record, explicitly contains no production observations, and deletes the temp database. A JSON view of an existing database:

```powershell
python -m addons.mes view demo-live.sqlite --mode PLC_BRIDGE order DEMO-WO-001
python -m addons.mes view demo-live.sqlite --mode PLC_BRIDGE roster DEMO-SHIFT-001
python -m addons.mes view demo-live.sqlite --mode PLC_BRIDGE ticket DEMO-TICKET-001
```

View may initialize add-on schemas but does not change ledger observations or QA. Invalid mode or unrelated non-Ledger database rejected.

## Embedded integration surface

Instantiate outside an active transaction:

```python
from operations import Ledger
from addons.mes import MES
ledger = Ledger("demo-live.sqlite", mode="PLC_BRIDGE")
mes = MES(ledger)
# Use the same observed bridge and runtime identity as operations.py.
```

Call these explicit methods from a local session/backend, not from the PLC and not autonomously. Human plans and fictional role attribution do NOT constitute authentication, approvals, regulatory signatures or operator permission.

### Workflow: plan → observe → trace

1. `create_worker("DEMO-OP", "OPERATOR")`, `create_worker("DEMO-SUP", "SUPERVISOR")`, and any fictional QA, MAINTENANCE, STORES role. Identifiers must be DEMO-prefixed synthetic tokens (never names or emails).
2. `create_shift("DEMO-SHIFT-001", start_ms, end_ms)`. Epoch ms; max 24 h. `assign_shift(shift_id, worker)` rejects conflicting personnel plans. `roster(shift_id)` returns planned_headcount, never actual attendance.
3. `create_order("DEMO-WO-001", 1, creator="DEMO-SUP")` selects existing inert-liquid recipe 1/2/3. Expected units derived from 20/40/60 L original demo model (40/80/120 units). A planned amount is **never** an observed result.
4. `schedule_order(order_id, shift_id=..., operator=..., supervisor=..., start_ms=..., end_ms=...)` checks role/roster, window and single-line overlapping plans. Schedule before native start. Same-record retry is idempotent. No automatic order execution, reassignment or hidden scheduling.
5. Start actual simulated process only through existing approved operator interface. Verify native same-runtime identity and bridge. Collect IDLE and subsequent batch start with core Ledger. Only when matching evidence exists, manually call `link_order(order_id, actual_run_id, actual_batch_id, supervisor="DEMO-SUP")`. Requires planned order window, original matching locked recipe, GOOD source-labelled first observed sample, digest/index consistency, matching Ledger start event and unique batch link. A missing start or conflicting recipe cannot be linked as observed. A batch is eligible for QA only by the core ledger's independent gate.
6. `mes.order(order_id)` returns dynamic status from core evidence (PLANNED/SCHEDULED, OBSERVED_NONTERMINAL, EVIDENCE_GAP, OBSERVED_ABORTED/FAULT, QA_HOLD, QA_PENDING, QA_RELEASED, REVIEW_REQUIRED), observed final units if terminal recorded, released/dispatched counts, actual batch report digest, overrun flag and append-only order events. Nonterminal means last observed, not current/live. Unobserved quantities stay null. Source mode included; no fake PLC read.
7. QA and shipment remain the core Ledger's explicit human-reviewed training operations. No simulated order can bypass HOLD. A contradiction after release is visible as REVIEW_REQUIRED.

### Maintenance evidence workflow

- `open_ticket("DEMO-TICKET-001", actual_run_id, actual_fault_heartbeat, opened_by="DEMO-OP")` requires a GOOD recorded sample with at least one observed active/latched fault bit; uses recorded mask + fingerprint, never a manually invented fault value. Unknown bits stay in unknown_mask.
- `assign_ticket(ticket, technician="DEMO-MAINT")` requires existing fictionally rostered MAINTENANCE worker on the action timestamp.
- `log_action(ticket, "DEMO-ACTION-01", technician="DEMO-MAINT", kind="INSPECTION_LOGGED")` logs a unique simulated review label. Other allowed labels: ESCALATED or SIMULATED_ACTION_RECORDED. No real work claims, reset, inspection instructions or control writes.
- `complete_review(ticket, technician="DEMO-MAINT", clear_heartbeat=actual_later_clear_heartbeat)` requires a later GOOD observation in the same runtime after the fictional action with the ticket mask no longer active/latched. If latest later observed sample is invalid or shows reassertion, review rejected. This is a recorded review completion, **not proof that a fix caused clearing, or that equipment is safe**. Core batch HOLD is unaffected.
- `ticket(ticket)` supplies the fictional action history, observed fault names/unknown mask, original sample fingerprint, review heartbeat and content digest.

## Tomorrow's gate

Only integrate into the isolated native IDE simulation and local browser after verifying current bridge tags, stable runtime identity, timestamp coverage, original ledger format and GUI synchronization. Do not link a historical trace without matching immutable ledger identity/heartbeat. PLC_BRIDGE mode is a declared source mode, **not authenticated provenance by itself**. If native integration is blocked, these tested add-on functions remain offline staging only.

## Limits

No genuine employee identities, timekeeping, payroll, performance ranking, autonomous agent control, actual PM service, regulatory signatures, role authentication, physical plant, validated prediction, actual customer orders, or real transaction. SQLite atomicity and uniqueness checks are tested; SHA-256 is not tamper-proof. Plan and evidence timestamps are explicit; stale or missing original start is not replaced by estimates. There is no hold override or actuator path.
