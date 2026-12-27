# SEIYTRON — Industrial Process Automation Digital Twin
**Technical Report & SOP — v1.0**
Prince Kumar, Sandip University, Nashik. 27 December 2026.
Source revision: `5d8b1609c24c4dec1e0f0178809605a99746a511`
> **Safety:** software-only isolated simulation; no physical PLC or certified protection.

## 1. Cover and metadata
[SEIYTRON](https://github.com/iamprince3/SEIYTRON) | [LinkedIn](https://www.linkedin.com/in/prince-kumar782/)

## 2. Executive summary
Coordinate modeled inert-liquid batch processing, coherent native telemetry and trustworthy local batch evidence with fault/stale-data guard.
Native CODESYS simulated batch plus guarded local bridge, coherent snapshot, browser 3D visualization, historian, validated mailbox and production plan. No physical pharma operation.
| Metric | Recorded evidence |
|---|---|
| Native terminal outcomes | 6/6 correct; 4 evidence clean / 2 held |
| Patched reader retest | 40 units at 1x, 151.19 s, mass error 0.000007629395 L |
| Hardened startup | Heartbeat 13→25; native read 149 ms; historian ready |
| Hardening checks | 42 deterministic, 7 Windows transport, 68 regression, 15 isolated HTTP/browser |
| Evidence register | 528 records, not 528 unique native runs |

## 3. PC prerequisites
CODESYS V3.5 SP22 Patch 5 (built-in simulator), Windows, Python, local browser, Three.js and SQLite. Native project exact source in restricted owner backup.
Authorized exact private native project required; public 51 native ST exports insufficient to reconstruct full native object/UI structure. Verify native SHA-256 from RESTORE.md; follow reviewed HARDENED_GUIDE; never overwrite original.
No physical GSD/EDS or IP mapping; isolated virtual target.

## 4. System architecture and modeled BOM
```text
Native CODESYS simulator ↔ guarded local bridge
Loopback backend ↔ browser: http://127.0.0.1:8771/
Coherent observer ↔ SQLite; no external endpoint or physical PLC IP.
```
| Component | Specification | Qty |
|---|---|---|
| Virtual reactor and holding tank | Synthetic volume / temperature | 2 |
| Virtual inlet valves / agitator | Modeled commands | 3 |
| Virtual fill / transfer | 0.5 L modeled containers | 1 line |
| Fictional recipes | 20/40/60 L references; 40/80/120 modeled units | 3 |
| Local bridge, browser and historian | Loopback, guarded snapshot + command mailbox | 1 suite |

## 5. I/O and tags
Actual selected symbolic variables; no physical addresses.
| Address | Tag | Type | Initial value |
|---|---|---|---|
| Symbolic | GVL_Seiytron.xStart | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xStop | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xReset | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xPause | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xResume | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xAckAlarm | BOOL | Not specified |
| Symbolic | GVL_Seiytron.eState | E_BatchState | E_BatchState.IDLE |
| Symbolic | GVL_Seiytron.xRunning | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xFault | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xPermit | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xBatchComplete | BOOL | Not specified |
| Symbolic | GVL_Seiytron.iRecipeSelect | INT | 1 |
| Symbolic | GVL_Seiytron.xInletValveA | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xInletValveB | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xAgitatorCmd | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xTransferCmd | BOOL | Not specified |
| Symbolic | GVL_Seiytron.xFillingCmd | BOOL | Not specified |
| Symbolic | GVL_Seiytron.rHeatingCmd | REAL | Not specified |
| Symbolic | GVL_Seiytron.rCoolingCmd | REAL | Not specified |
| Symbolic | GVL_Seiytron.rReactorVolume_L | REAL | Not specified |
| Symbolic | GVL_Seiytron.rHoldingVolume_L | REAL | Not specified |
| Symbolic | GVL_Seiytron.rTemperature_C | REAL | 22.0 |
| Symbolic | GVL_Seiytron.udiBatchID | UDINT | Not specified |

## 6. Control philosophy
- Operator START/STOP/PAUSE/RESUME/RESET and production-plan lock; valid commands only with coherent fresh data.
- Recipes are fictional inert-liquid training settings, not manufacturing formulations.
- Stale or disconnected evidence inhibits commands and freezes animation; held batches must not be retrospectively released.
```mermaid
flowchart TD
  S1["Validate session and coherent heartbeat"] --> S2
  S2["Lock production plan / select recipe"] --> S3
  S3["Run inlet, mixing and thermal sequence"] --> S4
  S4["Transfer to holding and modeled filling"] --> S5
  S5["Capture terminal outcome and evidence integrity"] --> S6
  S6["QA disposition only if evidence eligible; otherwise hold"]
```
Modeled container count = recipe volume / 0.5 L; 20/40/60 L → 40/80/120 containers. Additional patched-reader observed absolute mass error ≈ 7.63×10⁻⁶ L. This is simulated mass/volume accounting only, not physical metrology or QA release.

## 7. PLC program structure
- Native PLC_PRG and 51 final ST exports including GVL_Seiytron, GVL_Recipes, GVL_ProductionPlan, common fault/command blocks.
- Local guarded bridge, bounded transport retry, coherent read verification and read-only observer.
- Browser 3D/analytics, SQLite historian, command mailbox. Native Visualization build evidenced, native GUI capture absent in public repo.

## 8. Key logic
Actual excerpt:
```text
// Detect start command rising edge

rtStart(CLK := xStart);


// Stop and fault conditions have priority

IF xStop OR NOT xPermit OR xReset THEN

    xRunRequest := FALSE;

ELSIF rtStart.Q THEN

    xRunRequest := TRUE;

```
[Original source](https://github.com/iamprince3/SEIYTRON/blob/main/Industrial_HMI_V3_Accuracy/Source_Code_Production_Final/FB_StartStop.implementation.st)

## 9. Safety and alarms
| Code | Trigger | Response | Recovery |
|---|---|---|---|
| Stale telemetry | Disconnected or incoherent snapshot | Freeze animation, inhibit commands | Restore fresh validated heartbeat; do not backfill missing samples |
| Evidence gap | Real sample gap >3 s in prior terminal run | Hold 80-unit outcome; no retrospective release | Retain held evidence; repeat new authorized test |
| Native fault state | Injected simulated fault | State 90 evidence captured in browser | Clear modeled cause; qualified reset only |
| Plan lock | Operator plan changes invalid while locked | Prevent unintended recipe/order change | Use confirmed unlock/stop workflow |

## 10. New PC execution SOP
1. Obtain exact authorized native backup; verify hash c6538091a267e68a86c2f716af3166869a01c6c79f6a63bfa458ec4e0f4cce82; restore into a separate backup location.
2. Reviewed launcher expects D:\Project\Seiytron and D:\Project\CODESYS 3.5.22.50\CODESYS\Common\CODESYS.exe; adapt only with verified local install/guide.
3. Create empty Industrial_HMI_V3_Accuracy\ipc under the restored working copy; follow HARDENED_GUIDE to launch isolated native simulation; verify native session and historian readiness.
4. Open http://127.0.0.1:8771/ locally only. Confirm fresh heartbeat before operator commands. Lock plan, run controlled recipe and verify terminal evidence.
5. Shutdown cooperatively; do not force-close IDE, expose local endpoint or attach actual equipment.

## 11. Troubleshooting
| Issue | Handling |
|---|---|
| Native binary not in public clone | Exact owner-authorized backup is required; source text alone cannot guarantee native restoration. |
| Stale connection | Verify coherent session identity/heartbeat and guard; keep affected records held. |
| Evidence gap | Prior 80-unit record exceeded 3 s and remains held; do not treat regression cases as unique native batches. |
| No native GUI screenshot | Browser is synced virtual evidence, not native CODESYS GUI; do not caption otherwise. |

## 12. HMI evidence and conclusion
No physical pharma manufacturing, GMP validation, certified protection or predictive AI. Public native GUI images unavailable; exact native binary private and external WebVisu runtime unverified.

### Functional test evidence
Representative 24 records of the 528-case register, combining historical tests and last recorded regression group. Not 528 unique native batches. Full machine-readable register linked.
| Test | Expected | Observed | Status |
|---|---|---|---|
| Cyclic execution | heartbeat increases | (11.0, 21.0) | PASS |
| Invalid recipe | state FAULT 990 | 990 | PASS |
| Alarm acknowledge | acknowledged TRUE | TRUE | PASS |
| Reset invalid recipe | IDLE | 0 | PASS |
| Recipe 1 completion | state 110 | 110 | PASS |
| Recipe 1 dosing | 20 L | 20.0 | PASS |
| Recipe 1 container count | 40 | 40.0 | PASS |
| Recipe 1 mass balance | absolute error < 0.05 L | 0.0 | PASS |
| Recipe 1 energy | positive kWh | 0.287211716 | PASS |
| Recipe 2 completion | state 110 | 110 | PASS |
| Recipe 2 dosing | 40 L | 40.0 | PASS |
| Recipe 2 container count | 80 | 80.0 | PASS |
| test_packed_observation.PackedActualParser.test_mixed_sequence | Assertion identified by test name | ok | PASS |
| test_packed_observation.PackedActualParser.test_negative_read_duration | Assertion identified by test name | ok | PASS |
| test_packed_observation.PackedActualParser.test_nonfinite_real_rejected | Assertion identified by test name | ok | PASS |
| test_packed_observation.PackedActualParser.test_odd_sequence | Assertion identified by test name | ok | PASS |
| test_packed_observation.PackedActualParser.test_slow_read | Assertion identified by test name | ok | PASS |
| test_packed_observation.PackedActualParser.test_truncated_group | Assertion identified by test name | ok | PASS |
| test_native_atomic_retry.AtomicTests.test_bounded_persistent_failure_keeps_old_snapshot | Assertion identified by test name | ok | PASS |
| test_native_atomic_retry.AtomicTests.test_retry_initial_move | Assertion identified by test name | ok | PASS |
| test_native_atomic_retry.AtomicTests.test_retry_stale_reader | Assertion identified by test name | ok | PASS |
| test_transfer_precision.PrecisionRegression.test_actual_FLOAT32_residual_case | Assertion identified by test name | ok | PASS |
| test_transfer_precision.PrecisionRegression.test_shared_native_guard | Assertion identified by test name | ok | PASS |
| test_transfer_precision.PrecisionRegression.test_six_numerical_references | Assertion identified by test name | ok | PASS |
[Full source](https://github.com/iamprince3/SEIYTRON/blob/main/Testing/Validation_Case_Register.json)
![Genuine local browser control room; not native PLC GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/01-hardened-control-room.png)
Genuine local browser control room; not native PLC GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/01-hardened-control-room.png)
![Genuine browser analytics](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/02-hardened-analytics.png)
Genuine browser analytics — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/02-hardened-analytics.png)
![Genuine stale-data diagnostics](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/03-stale-connection-diagnostics.png)
Genuine stale-data diagnostics — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/03-stale-connection-diagnostics.png)
![Genuine historical browser 3D running capture](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/Historical_Live3D/Live3D_Actual_Running.png)
Genuine historical browser 3D running capture — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/Historical_Live3D/Live3D_Actual_Running.png)
![Browser view of confirmed native plan-lock readback](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/25-confirmed-native-plan-lock.png)
Browser view of confirmed native plan-lock readback — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/25-confirmed-native-plan-lock.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/04-previous-native-state-20.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/04-previous-native-state-20.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/05-previous-native-state-40.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/05-previous-native-state-40.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/06-previous-native-state-80.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/06-previous-native-state-80.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/07-previous-native-complete.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/07-previous-native-complete.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/08-logistics-view.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/08-logistics-view.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/09-reactor-closeup.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/09-reactor-closeup.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/10-filling-closeup.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/10-filling-closeup.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/11-plan-lock.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/11-plan-lock.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/12-operator-stop.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/12-operator-stop.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/13-connect-plc.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/13-connect-plc.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/14-source-explorer.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/14-source-explorer.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/15-holding-state.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/15-holding-state.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/16-completed-40.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/16-completed-40.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/17-E38_Process_State_50.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/17-E38_Process_State_50.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/18-E40_Process_State_90.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/18-E40_Process_State_90.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/19-E28_Native_Plant_State_90.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/19-E28_Native_Plant_State_90.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/20-E56_V2_Actual_Detail.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/20-E56_V2_Actual_Detail.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/21-E57_V2_Actual_Preview.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/21-E57_V2_Actual_Preview.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/22-E43_Control_Mobile.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/22-E43_Control_Mobile.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/23-E41_Analytics_Mobile.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/23-E41_Analytics_Mobile.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/24-evidence-center-held-batch-excerpt.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/24-evidence-center-held-batch-excerpt.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/Historical_Live3D/Live3D_Actual_Stopped.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/Historical_Live3D/Live3D_Actual_Stopped.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/Historical_Live3D/Live3D_Actual_Top.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/Historical_Live3D/Live3D_Actual_Top.png)
![Genuine local browser evidence; not native IDE GUI](https://github.com/iamprince3/SEIYTRON/raw/main/Screenshots/Historical_Live3D/Live3D_Disconnected_Evidence.png)
Genuine local browser evidence; not native IDE GUI — [source](https://github.com/iamprince3/SEIYTRON/blob/main/Screenshots/Historical_Live3D/Live3D_Disconnected_Evidence.png)

### Engineering source documents
- [Documentation/SEIYTRON_Industrial_Technical_Report.pdf](https://github.com/iamprince3/SEIYTRON/blob/main/Documentation/SEIYTRON_Industrial_Technical_Report.pdf)
- [Industrial_HMI_V3_Accuracy/Hardened_Validation.md](https://github.com/iamprince3/SEIYTRON/blob/main/Industrial_HMI_V3_Accuracy/Hardened_Validation.md)
- [Industrial_HMI_V3_Accuracy/HARDENED_GUIDE.md](https://github.com/iamprince3/SEIYTRON/blob/main/Industrial_HMI_V3_Accuracy/HARDENED_GUIDE.md)
- [Testing/README.md](https://github.com/iamprince3/SEIYTRON/blob/main/Testing/README.md)
- [RESTORE.md](https://github.com/iamprince3/SEIYTRON/blob/main/RESTORE.md)
- [Diagrams/README.md](https://github.com/iamprince3/SEIYTRON/blob/main/Diagrams/README.md)
