# SEIYTRON V3 — operations staging (22 Dec 2026)
This is a **tested offline implementation**, not an integrated PLC release. It contains no second plant simulation, no PLC write operations, no external networking, no paid services, and no software installation. Exact qualified variable names were extracted from the saved operational CODESYS source handoff. V2 running schema, runtime identity and bridge extension still require validation on the Windows PC.

## What exists
- Append-only timestamped SQLite observations and event records, unique runtime/heartbeat and batch keys, duplicate detection, transaction-based simulated QA release and stock allocations.
- Release held on missing start/terminal evidence, stale/invalid observations, fault/abort, recipe/count/volume mismatch, mass balance, or conflicting terminal evidence. A later conflict freezes unreleased or remaining stock; any prior demonstration shipment needs a human reconciliation. Demo-only labels and fictional dealer deliveries, reverse serial lookup.
- Read-only, rule-based diagnoses based on actual fault bits in ST, not a predictive AI. No automation of commands or approvals.
- Printable self-contained HTML and JSON batch report with evidence digest; PDF export from browser Print to PDF, not a compliance signature.
- Separate recorded native IDE trace: 209 historical samples, three completed demo recipes, 40/80/120 bottles. This trace is missing runtime identity, heartbeat, fault/recipe lock and other tags; it cannot be used for release or inserted as live data.

## Offline checks (Python 3.10+ standard library)
```powershell
cd D:\Project\Seiytron\Industrial_V3_Staging
python -m unittest discover -s tests -v
python cli.py historical-reference reference/Native_Operational_Trace.csv --output reference/reference_summary.json
```
All tests use temporary, explicitly synthetic databases; the historical-reference test reads existing measured simulation evidence. No installed requirements.

## Tomorrow's integration gate
1. Back up V2 and preserve existing native projects. Start its own isolated built-in CODESYS simulation; do not target old Conveyor or use physical PLC. Confirm actual visual controls and same-runtime two-way UI commands independently. If no valid runtime, stop live integration.
2. Inspect the existing bridge and extend its *read* allowlist with the names in `tag_map.json`, only if all exist in V2. Decode values to native JSON numbers and booleans using documented script APIs. Take a coherent snapshot; if the reads span PLC scans, use a verified consistent-scan method or explicitly mark invalid. Never substitute defaults, fabricate timestamps/values or create a second plant.
3. Use one stable run ID from the verified bridge instance per PLC execution (new ID on confirmed PLC restart, not every collector reconnect); emit epoch ms capture time, GOOD only for current non-stale data. Publish atomically to a local read-only input file with `{"run_id":"...","captured_ms":...,"quality":"GOOD","source":"PLC_BRIDGE","tags":{...}}`. A runtime identity cannot be safely recovered from batch count alone. Do not bind arbitrary external data. Compare bridge identity and observed heartbeat with the GUI before testing.
4. Start collector before native START, including IDLE observation. Poll the same runtime and observe completion. If genuine snapshot coverage is insufficient, the ledger must remain HOLD.
5. Example commands after verified bridge integration (paths/examples only):
```powershell
python cli.py --db demo-live.sqlite --mode PLC_BRIDGE watch actual-bridge-snapshot.json --seconds 120
python cli.py --db demo-live.sqlite --mode PLC_BRIDGE show ACTUAL-RUN-ID 1
python cli.py --db demo-live.sqlite --mode PLC_BRIDGE diagnose ACTUAL-RUN-ID 1
python cli.py --db demo-live.sqlite --mode PLC_BRIDGE report ACTUAL-RUN-ID 1 --output batch-1
```
6. QA release is a human-reviewed training action after checking observed batch and evidence. Never represent as pharmaceutical validation.
```powershell
python cli.py --db demo-live.sqlite --mode PLC_BRIDGE release ACTUAL-RUN-ID 1 --reviewer DEMO-QA
python cli.py --db demo-live.sqlite --mode PLC_BRIDGE dispatch ACTUAL-RUN-ID 1 --shipment DEMO-ORDER-1 --dealer DEMO-DEALER-A --qty 10
python cli.py --db demo-live.sqlite --mode PLC_BRIDGE dispatch ACTUAL-RUN-ID 1 --shipment DEMO-ORDER-2 --dealer DEMO-DEALER-B --qty 30
```
Allocation assumes reviewed 40-unit batch. Change only based on actual observations. All operations local; no real order, sales, drug or shipment.

## Limitations / unreleased controls
- Source mode is a required label and database separation, **not proof of authenticated PLC origin**. The bridge and runtime identity must be independently verified. A local user can tamper with files/database; plain SHA-256 detects inconsistency, not intentional forgery. No role authentication, cryptographic sign-off, regulatory compliance, or ERP integration.
- Collector rejects stale, missing and malformed GOOD records and invalid chronology. Gaps more than 3 s or invalid snapshots invalidate release. It cannot prove an unsampled transient or a native output change. Evidence is not a safety interlock, not an actuator, not a substitute for validated PLC controls.
- Single normal observed reference per recipe is not a statistical baseline. No inference of real process capability or validated model.
- Tests verify software logic, not the Windows integration. Native HMI/3D and batch proof are next.

## Expanded module bundle
See INTEGRATION_README.md and run RUN_OFFLINE_CHECKS.py for all V3 modules. The initial 37-test transcript records the prior checkpoint; COMBINED_TEST_RESULTS.txt records the final expanded run. Native, browser and real-time integration remain the Windows acceptance gates.
