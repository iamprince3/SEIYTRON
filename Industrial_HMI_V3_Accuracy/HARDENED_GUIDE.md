# SEIYTRON | Reliability revision
## Purpose
Improve resilience of a genuine native CODESYS software simulation without
changing its process/control logic or hiding missing observations.

## Native selection
The original, compiled and previously six-recipe-verified V3 native project is
retained byte-for-byte. The separate six-scan cadence candidate compiled with
no errors but encountered a genuine greater-than-three-second native transport
gap in normal-speed tests. It is not the active hardened release.

## Runtime hardening
- Windows snapshot reads use a read-only handle that shares delete access to support atomic replacement. Transient I/O is retried without creating a false evidence gap only while the previous actual GOOD observation is within the unchanged 3-second window. A longer gap or malformed/expired sample continues to block QA.
- A bridge termination marker inhibits commands immediately when it belongs to
  the current session. An old marker cannot invalidate a newer run.
- The backend requires a fresh, coherent, correctly identified native RUN latch
  and agreement between shared browser values and native canonical values.
  Incomplete or unreadable snapshots are historical; no automatic PLC restart.
- START additionally requires the local historian to have observed fresh IDLE
  for the current runtime. Evidence cannot be fabricated or interpolated.
- A disconnected browser poll times out; controls and animation remain inhibited.
- Separate evidence center shows historical batch counts, evidence disposition,
  actual trends, discontinuities, sample hashes and run selection. This is
  strictly read-only and is not an alternative simulator.
- The previously held 80-unit batch remains held; native completion and QA
  eligibility are different. Do not retroactively credit it.

## Use
1. Complete any prior run and close CODESYS normally when no live session is
   needed. The launcher refuses to force-close any IDE or unrelated service.
2. Double-click START_SEIYTRON_HARDENED.cmd. Wait for native RUN and a fresh
   IDLE historian observation on the same run. Nothing starts automatically.
3. Use http://127.0.0.1:8771/ and the Evidence Center link.
4. If the prior plan is held, inspect Evidence Center, then archive the held
   plan with an explicit reason while the new PLC is IDLE. The prior evidence
   stays archived, without manufactured credit.
5. OPEN_EVIDENCE_CENTER.cmd regenerates an offline historical report without
   starting the PLC. VIEW_SOURCE.cmd opens the genuine
   exported source. For native offline editing, close running simulation
   cooperatively, then open SEIYTRON_Industrial_HMI_V3_Production_Final.project.

## Recovery / limitations
The original V3 project, exports, launcher, and earlier restore ZIP are kept.
Do not force-kill active CODESYS or overwrite original files. Native IDE
scripting may be modal; concurrent interactive native VISU_Main or authenticated
external WebVisu was not proven. The 3D plant is an educational schematic driven
by observed native tags, not a certified CAD layout or hardware deployment.
A software test cannot guarantee that Windows scheduling or future hardware
conditions will never cause a gap; a gap must continue to block QA eligibility.
