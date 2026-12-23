# Final integration scripts | Windows 11
These commands are staged and tested using standard Python on cloud, including real loopback HTTP on a synthetic fixture. Actual Windows paths, native CODESYS compile, V2 bridge source, browser/WebGL and PLC execution remain to be checked after PC reconnect. Do not treat fixture or historical output as live evidence.

## 1. Stage and preserve existing project
- Use the exact final kit ZIP's SHA-256 provided in delivery receipt. Run preflight from the trusted extracted script (or original trusted copy); a hash check alone is not a signature.
- Verify (does not write):
  python integration_preflight.py verify PATH_TO_FINAL_KIT.zip --sha256 EXPECTED_SHA256
- Stage (only a new directory, verifies archive CRC and every file SHA-256; does not overwrite):
  python integration_preflight.py stage PATH_TO_FINAL_KIT.zip --sha256 EXPECTED_SHA256 --destination D:\Project\Seiytron\Industrial_V3_Staging
- In the new extracted folder run python RUN_OFFLINE_CHECKS.py. Tests write only test logs and temporary fixtures. Verify archive/manifest before rerunning, since test logs are replaced with new measurements.
- Inspect exact local V2 native project and scripts:
  python integration_preflight.py inspect D:\Project\Seiytron
- If working copy does not already exist, create a verified bounded new V3 sibling, not another C-drive copy:
  python integration_preflight.py checkpoint D:\Project\Seiytron --destination D:\Project\Seiytron\Industrial_HMI_V3
  This copies the existing V2 directory and hash-checks every file and original. It does not open CODESYS or change the original. Never rerun against existing directory. If a reparse point or scope/size limit is hit, stop and inspect.

## 2. Connect to real CODESYS simulation (only after actual PC access)
Open the known exact native project from the V3 copy (use the existing .project filename until a native Save As is verified). Inspect V2 launcher, its scripts and live source, and confirm same isolated runtime. Do not target a physical PLC or unrelated Conveyor; no credentials bypass. Follow INTEGRATION_README.md for the direct/latched read adapters. Write only actual coherent PLC tags to a normalized local JSON snapshot with verified runtime ID and source PLC_BRIDGE. The adapter cannot authenticate runtime by itself. Use SnapshotPublisher to suppress duplicate heartbeat rather than refresh timestamps. No controller command added by these scripts.

## 3. One local collector + dashboard command
From extracted kit, after confirming the original bridge is producing real observations:
  python observer_runner.py --db demo-live.sqlite --snapshot ACTUAL_SNAPSHOT_PATH.json --mode PLC_BRIDGE --run-id ACTUAL_RUNTIME_ID --seconds 300 --port 8770 --summary observed-session.json
The observer runs for a bounded interval, writes ledger events and opens local read-only API at http://127.0.0.1:8770. In browser choose Connect loopback evidence API. It rejects wrong runtime IDs and stale/malformed inputs, does not write PLC. Starts no broker. Only use actual verified runtime ID; do not hard-code fixture data or create a second plant. It stops its own API on exit. For different native session, stop observer, establish new actual runtime identity and restart explicitly. Use existing native/3D command surfaces for actual START/STOP.
 
## 4. Automatic contract gate capture (optional if supported by actual isolated simulator)
While observer is running, record each step via the existing native/bridge controls and capture real HTTP/SQLite evidence:
  python live_acceptance.py capture --db demo-live.sqlite --port 8770 --run-id ACTUAL_RUNTIME_ID --phase idle_before --output idle_before.json
Then repeat the command with a different phase and output at each actual stage:
- idle_before, idle_after: observe genuinely advancing PLC heartbeat in stable IDLE.
- paused_last: pause ONLY source reader while local HTTP/API stays up, capture last snapshot promptly before it is stale. After >3 s, capture stale; HTTP 200 must not advance source sample timestamp/terminal count. Resume native sample source and capture recovered only after genuinely fresh heartbeat.
- native_start_before/native_start_after: actual native VISU START must cause observed state 10..100 from IDLE, and must be visible in actual V2 browser. Separately capture native and browser evidence.
- browser_stop_before/browser_stop_after: start existing supported demo browser STOP while native runtime is active, actual state must become ABORTED=900. Keep new operations dashboard read-only. Record screen/native watch evidence of actor and observed transition.
- replay_before/replay_after: after actual completed batch evidence, replay the exact previous terminal snapshot in a controlled local collector test without altering actual PLC/source timestamp; record no duplicate terminal event, no additional labels. Do not falsify a real live source; if this replay cannot be performed safely, leave unverified.
- Every phase must use the same independently verified runtime for one test sequence and current, actual source data. Capture does not itself perform PLC controls or test actor. On restart begin fresh sequence.

  python live_acceptance.py check idle_before.json idle_after.json paused_last.json stale.json recovered.json replay_before.json replay_after.json native_start_before.json native_start_after.json browser_stop_before.json browser_stop_after.json --output live-contract-gates.json

Every missing phase stays NOT_RUN and failed predicate remains FAIL. This report verifies observed telemetry/ledger/API contracts, not native identity or WebGL quality itself. Save actual source-watch/native HMI/3D screenshot or video evidence independently, plus observed latency and pipeline traces. Keep 10:00 IST stop and disclose any blocked checks. Do not relabel fixture data as PLC_BRIDGE to pass.

## 5. Human-reviewed simulated batch release, labels, dispatch
Use CLI documented in INTEGRATION_README.md and module READMEs. Only after live normal batch + consistent terminal proof. Use fictional MES order, QA review, and dealer. Validate actual faulted batch HOLD, actual stock conservation, terminal replay, and stale lock. PDF generated by:
  python cli.py --db demo-live.sqlite --mode PLC_BRIDGE report ACTUAL_RUNTIME_ID ACTUAL_BATCH_ID --output batch-actual
  python -m addons.reporting.batch_pdf batch-actual.json batch-actual.pdf
All source-mode and actual native evidence requirements apply. No regulatory or real transaction claim.
