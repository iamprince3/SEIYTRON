# SEIYTRON V3 | Complete offline module staging
**22 December 2026 | Original Windows project unchanged.**

This replaces tonight's smaller operations-only staging archive. All planned two-hour sprint modules are now prepared as separate portable packages. 222/222 offline Python/Node tests passed, including a complete synthetic batch workflow across work order, ledger, QA disposition, stock, dispatch, PDF, read API and UI renderer. Historical trace analysis is grounded in the 209 native CODESYS observations from earlier actual software simulation. Tests are not proof of live native PLC integration, real manufacturing, pharmaceutical quality or real industrial deployment.

## Module map and readiness
|Module|Path|Offline verification|Dependency/installation tomorrow|
|---|---|---|---|
|Existing process control|Original V2 on PC; operational source reference tag_map.json|Prior native evidence; do not rebuild process logic|Check V2 exact file and runtime|
|Native HMI & coherent telemetry|addons/native_hmi|ST mapping and no original-tag writes statically checked|Compile optional ST only if needed; verify native HMI|
|Industrial IoT/read adapter|addons/io_gateway|Typed snapshot, scan/sequence guards, no stale timestamp refresh, local read-only API|Fit existing real bridge callbacks; no broker or external services|
|Batch ledger and quality|operations.py, cli.py|SQLite, review, hold/release, label allocation, atomic dispatch, traceability|Observe actual runtime ID, actual idle/start/terminal evidence|
|MES, workforce, maintenance|addons/mes|Order/shift plans, observed batch linking, fictional maintenance review|Make fictional order/role setup before batch; no real staff or ERP|
|Evidence analytics & advisory|addons/analytics|Phase reference, limits/coverage, rule diagnostics, modeled throughput|Read captured actual samples; no ML training on three old runs|
|Future ML readiness|addons/analytics/model_readiness.py|Whole-runtime group splits and data sufficiency gate|Real witnessed repeated batches required; remains untrained|
|Reporting|addons/reporting|PDF integrity test and visually inspected two-page fixture output|Generate actual batch PDF only from observed full report|
|Operations command centre|addons/ui|JS syntax, DOM-double tests, source/identity/freshness, charts and cross-module contract|Use same-origin verified read-only API, actual browser layout test|
|3D process inspection layer|addons/twin3d|31 Node mapping/lifecycle/stub tests|Mount into existing Three scene with verified runtime; actual WebGL/FPS pending|

All output figures are software-model quantities. The synthetic fixtures included for test/preview are marked and cannot be inserted into a PLC_BRIDGE-mode ledger. A source label is not authenticated provenance, no test claims otherwise. Original trace only gives 1 normal run/recipe; not sufficient for predictive model training.

## Run the entire offline suite on Windows
Unzip into a NEW D:\Project\Seiytron\Industrial_V3_Staging folder; if a previous folder exists, use a distinct folder. Verify archive SHA-256 separately from the supplied release receipt and MANIFEST.json. Run from extracted root:
   python RUN_OFFLINE_CHECKS.py
Requires the existing Python and Node, no npm/pip installations. It writes COMBINED_TEST_RESULTS.txt and COMBINED_TEST_SUMMARY.json. The earlier test results are from cloud; rerun on actual Windows. Any missing suite is not a pass. Review per-group results. Do not start an additional PLC unless exact isolated target confirmed.

## Ordered integration tomorrow 08:00–10:00 IST
1. Backup actual V2 native .project and browser assets in new working version. Inspect existing script and verify native START -> same-runtime browser state transition and browser STOP -> native state. If unavailable, preserve existing tested browser-led workflow and explicitly disclose limitation. Never connect to unrelated Conveyor or bypass credentials.
2. Feed exact tag_map qualified variables through an actual read-only adapter into coherent snapshots. Try direct same-scan bracket first (read_coherent), then optional V3 native snapshot POU (read_latched) only if verified target permits compiling new V3 copy. Preserve last good timestamp; SnapshotPublisher skips duplicate heartbeats. Fail closed on missing native symbols or incoherent scans. Do not inject training fixture into live path. Verify PLC clock/heartbeat/run identity, document measured data acquisition, save evidence.
3. Start operations CLI collector before the IDLE-to-START transition. Establish a fictional MES plan and role roster, then link work order only after observed valid start. Use known supported demo recipe only. Store real capture samples, terminal counts and fault/abort evidence. Validate HOLD on incomplete/fault/stale observations.
4. Start read-only dashboard from package root: python -m addons.io_gateway.read_api --db demo-live.sqlite --port 8770. Use loopback only, not a public service. Open via local browser; connect read-only API. Confirm same source/runtime/heartbeat, charts and explicit stale after data stops. Render context/quality trends. If existing V2 shell can safely embed panels with same-origin route, integrate; otherwise keep separate local dashboard rather than enabling CORS or public service. Mount optional Three schematic within existing renderer only after inspecting space, tags and resources; no independent simulator or render loop.
5. Human-reviewed simulated QA release after verified normal terminal evidence. Split observed 40 units into 10/30 fictional allocation example only if actual observed count is 40, verify stock and serial lookup. Repeat/replay duplicate and negative allocation test. Generate actual batch HTML/JSON/PDF via selected runtime/batch. Test supported fault and blocked QA/dispatch. Show read-only rule/phase comparison and role/maintenance issue evidence where available, no auto reset or recommendation controls.
6. Capture genuine native HMI and browser screenshots, actual trace/logs, measured latency/FPS, archive manifest. Save checkpoints continuously. Do not claim all tests are live because offline passed; record native build/bridge status separately. If integration incomplete by 10:00, deliver actual results and pending gates. No physical plant, real drug manufacture, compliance, internet publishing, billing, paid services or new installations.

## Important pending checks
- Native V3 ST templates have static symbol checks only, not a CODESYS build. V2's actual native HMI-to-browser same-session proof still required.
- Browser/Three WebGL rendering, real runtime loop, latency, and RTX 3050 performance not verified here. Existing Chromium launcher was present but the binary absent; no install was attempted.
- No MQTT/OPC UA endpoint security changes or new broker. Optional telemetry envelope already ready; any secure external integration requires separate actual support and consent.
- Historical reference and source-labelled observations are not proof of real plant or production validation. QA/labels/orders are fictional demo-only. No true electronic signature.

## Final integration scripts (superseding kit)
Use FINAL_INTEGRATION_COMMANDS.md; integrated preflight verifies exact ZIP SHA and safe member hashes, creates a new staging folder and bounded verified V2 sibling copy, without native modifications. observer_runner combines the bounded read-only local collector and evidence HTTP API. live_acceptance captures and checks required state/heartbeat, stale HTTP, recovery, terminal replay and actor-transition contracts. Its tests are offline; actual live captures are deliberately not fabricated. Use the latest COMBINED_TEST_SUMMARY.json for the final test count (earlier 197-test round was the previous kit).
