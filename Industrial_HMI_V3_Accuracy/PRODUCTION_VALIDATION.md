# SEIYTRON | Final production validation

Developer: Prince Kumar, B.Tech Electrical Engineering, Sandip University. This is an academic inert-liquid CODESYS simulation. No real medicine formulation, physical plant, industry certification, real sales or safety-rated control is represented.

## Native build and source
- Final project: SEIYTRON_Industrial_HMI_V3_Production_Final.project
- SHA-256: c6538091a267e68a86c2f716af3166869a01c6c79f6a63bfa458ec4e0f4cce82
- Actual installed CODESYS V3.5 SP22 Patch 5 build: see Build_Final_Transfer_Precision.txt (0 errors, 0 warnings).
- 182 native VISU_Main elements; 51 original ST exports in Source_Code_Production_Final.
- Native coherent transport: eight groups carrying 52 actual latch fields, same even sequence, bounded 800 ms read; stale data blocked.

## Offline verification
- Original integration kit: 222/222 Windows offline tests.
- Production planning/service: 50/50.
- Packed parser: 12/12, FLOAT32 transfer-model regressions: 3/3, operator UI: 19/19, Windows atomic-write retry: 3/3. These are separately executed suites, not actual PLC runtime measurements.

## Actual recipe matrix
| Recipe | Speed | Native filled units | Expected | Input L | Filled L | Waste L | Mass residual L | Sim seconds | Wall seconds | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 1x | 40 | 40 | 20 | 19.99999 | 0 | 7.629395e-06 | 149.6 | 167.27 | PASS |
| 2 | 1x | 80 | 80 | 39.99999 | 40 | 2.288818e-05 | -3.051758e-05 | 280.7 | 310.63 | PASS |
| 3 | 1x | 120 | 120 | 59.99999 | 60 | 9.918213e-05 | -0.0001068115 | 419 | 462.36 | PASS |
| 1 | 10x | 40 | 40 | 20 | 20 | 0 | 0 | 149 | 19.73 | PASS |
| 2 | 10x | 80 | 80 | 40 | 40 | 0 | 0 | 281 | 34.51 | PASS |
| 3 | 10x | 120 | 120 | 60 | 60 | 0 | 0 | 419 | 49.61 | PASS |

## Actual production acceptance
32/32 recorded checks.
- PASS: Actual native plan tags synchronized in idle
- PASS: Real Chrome layout: 50 SKUs, four charts, rounded controls
- PASS: Audio user-gesture enable
- PASS: 50 inert training products
- PASS: Plan math 200 units, 100 L, 120+80
- PASS: Insufficient inventory rejected
- PASS: Invalid target rejected
- PASS: Explicit simulated stock setpoint native readback
- PASS: Native confirmed LOCK 40
- PASS: Wrong recipe blocked under lock
- PASS: Locked stock entry rejected
- PASS: Recipe 1 at 1x
- PASS: Native-latched 3D renderer exact values
- PASS: All four native interval-derived flows observed
- PASS: Actual batch credited once after core ledger evidence
- PASS: Completed target cannot overrun
- PASS: Target remains blocked after native RESET
- PASS: Native confirmed unlock
- PASS: Browser page errors
- PASS: Original source viewer renders 51 native ST exports
- PASS: Source filter exposes actual declaration and implementation
- PASS: Recipe 2 at 1x
- PASS: Recipe 3 at 1x
- PASS: Recipe 1 at 10x
- PASS: Recipe 2 at 10x
- PASS: Recipe 3 at 10x
- PASS: Final native idle 1x
- PASS: Actual simulated sensor fault latched
- PASS: Fault clear, acknowledgement and reset
- PASS: Stale link explicitly disconnected
- PASS: Fresh native data recovered
- PASS: Reset only simulated inventory to nominal stock

## Browser and graph workspace
9/9 two-workspace layout checks.
- PASS: Control tab owns 3D and controls, hides graphs - 2
- PASS: Analytics owns four independent charts and diagnostics - 4 observed samples
- PASS: History retained and advances across tab switch - ['4 observed samples', '6 observed samples']
- PASS: Keyboard tab navigation - ArrowLeft
- PASS: No duplicate DOM IDs - Unique widget IDs
- PASS: Actual WebGL renderer present - ANGLE (Intel, Intel(R) UHD Graphics (0x0000468B) Direct3D11 vs_5_0 ps_5_0, D3D11)
- PASS: 390px control layout no horizontal scroll - {'scroll': 390, 'width': 390}
- PASS: 390px analytics charts visible - {'scroll': 390, 'width': 390}
- PASS: No browser page exceptions - []
- Optional flow and energy charts + native CSV: {'pass': True, 'visible_charts_if_expanded': 6, 'csv_observed_rows': 6, 'runtime': '[runtime identifier withheld]', 'range': '30', 'page_errors': []}
- Connect PLC verification: {'pass': True, 'actual_initial': 'PLC verified · advancing heartbeat', 'isolated_browser_disconnection': 'No fresh PLC. Run START_SEIYTRON.cmd and reconnect.', 'actual_reconnected': 'PLC verified · advancing heartbeat', 'page_errors': [], 'qualification': 'Browser request failure simulated in isolated browser only; actual native runtime continued, no PLC commands.'}
- Direct browser control tests: [{'test': 'Actual browser Check materials and LOCK button native readback', 'pass': True, 'detail': {'plan_locked': True, 'plan_hold': False, 'plan_target_units': 40, 'plan_completed_units': 0, 'plan_remaining_units': 40, 'plan_next_recipe': 1, 'plan_reason': 0, 'stock_result': 0}}, {'test': 'Actual browser Unlock button', 'pass': True, 'detail': {'plan_locked': False, 'plan_hold': False, 'plan_target_units': 0, 'plan_completed_units': 0, 'plan_remaining_units': 0, 'plan_next_recipe': 0, 'plan_reason': 0, 'stock_result': 0}}, {'test': 'Actual green START control', 'pass': True, 'detail': {'batch': 9, 'state': 10}}, {'test': 'Actual amber PAUSE', 'pass': True, 'detail': 120}, {'test': 'Actual RESUME', 'pass': True, 'detail': 9}, {'test': 'Actual red STOP', 'pass': True, 'detail': 900}, {'test': 'Actual RESET returns idle', 'pass': True, 'detail': 0}, {'test': 'Actual browser control page errors', 'pass': True, 'detail': []}]

## Actual 200-unit ecosystem
16/16 recorded ecosystem checks.
- PASS: Final hardened packet parser native session
- PASS: Native plan lock 200, exact 120+80 decomposition
- PASS: Fictional planned roster, no actual attendance
- PASS: Two nonoverlapping planned work orders created before native start
- PASS: MES work order linked to actual ledger start 1
- PASS: Native + core ledger actual unit credit 1
- PASS: Simulated QA, unique labels, dealer shipment and duplicate prevention 1
- PASS: Incompatible recipe blocked between planned batches
- PASS: MES work order linked to actual ledger start 2
- PASS: Native + core ledger actual unit credit 2
- PASS: Simulated QA, unique labels, dealer shipment and duplicate prevention 2
- PASS: 200-unit target cannot overrun
- PASS: Exact material consumption over 200-unit plan
- PASS: Completed plan archived with 200 actual credited units
- PASS: Overall fictional labels, dispatch, remaining stock
- PASS: Final native idle normal speed

## Retained engineering failures and corrections
- Initial 20 L, 1x: 39 rather than 40 filled containers due minimum-fill numerical threshold. Corrected using actual-volume MIN and one shared tolerance; no mass invented.
- 40/40 batch with missing transport observations was held by evidence gate, not falsely credited. Verified held-plan archive and native reset/unlock. Packed telemetry reduced read overhead; native-latched observations were verified.
- 40 L at 1x, pump stopped with 2.288818e-05 L remaining (pump threshold 0.001 L; sequencer threshold 0.00001 L). Captured case, aborted safely, kept evidence. Final native project uses one exact numerical empty threshold and actual MIN transfer; no small residual discarded or fabricated.

## Operational limits
- Physical installation, pharmaceutical GMP, production equipment safety, predictive AI, actual factory workers, external authenticated OPC UA and native WebVisu not established.
- Plant geometry is an expanded schematic, not surveyed dimensions or AutoCAD drawings; graphic recipe scaling is explicitly labelled. Native flow is interval-derived, not a separate calibrated meter.
- Accelerated 10x simulation may skip very short observed stages. Terminal volume/count checks do not imply every intermediate state was recorded.
- CODESYS IDE built-in simulator script is modal and disables its normal editor menus; original native project is editable offline. Simultaneous independent native editor/WebVisu + browser needs separately authenticated runtime transport, not verified.
- Browser sound opt-in and event tracking tested; actual acoustic output not measured.
- Native GUI: Final native project opened in CODESYS scripting session. The separate manual editor visual check could not be completed because the window was minimized; simultaneous independent native GUI and browser use is not verified. Final native RUN and browser same-runtime reconnection were independently verified.

## Start / restore
- Double-click START_SEIYTRON.cmd (local simulator bridge and dashboards). Local http://127.0.0.1:8771/ and http://127.0.0.1:8770/.
- Browse actual source via VIEW_SOURCE.cmd or http://127.0.0.1:8771/source.
- To edit in native CODESYS, safely finish/reset and unlock the plan, then OPEN_NATIVE_EDITOR.cmd; local digital twin becomes stale while editing.
- Read OPERATOR_GUIDE.md and restore manifest. Original V2 project SHA-256 was checked unchanged (FAAFDC14132EE568221C2F41ABE7CBD83A7B784F66E1429DE60FB85353C6A460).
- No public repository or unrelated engineering project changed. During final shutdown a Windows snapshot-file sharing error was observed; bounded retry was installed and 3/3 offline recovery cases passed; no prior test evidence altered.

Final restart: native RUN/IDLE, two advancing heartbeats, plan synchronized, same-runtime observer. See Final_Restart_Verification.json. The latest recovered version remains live on 127.0.0.1:8771.
