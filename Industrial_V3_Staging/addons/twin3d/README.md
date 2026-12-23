# SEIYTRON V3 optional industrial schematic layer

**Offline-ready add-on; not an integrated or live digital twin release.** The existing Windows V2 Three.js renderer, bridge, controls and CODESYS runtime were unavailable here. No new Three.js packages were installed. This add-on is a read-only visual layer for the existing native simulation; no PLC writes, device connectivity, independent process simulation, predictive control, personnel tracking, or live/regulatory claim.

## What is staged

- `telemetry.mjs` — validates the exact 22-tag V3 contract in `../../tag_map.json`, accepts either normalized observation or its qualified-tag envelope, and enforces explicit runtime/source binding, type/range checks, monotonic time/heartbeat/batch ID and a 3-second freshness gate. Missing data is never replaced with defaults. Duplicate heartbeat cannot renew validity or heal a prior invalid observation; new observed samples may resume geometry after a gap, but do not prove complete coverage.
- `factory-layer.mjs` — creates an isolated, disposable scene group using the existing injected Three.js module and existing scene. Schematic RAW-A/B, reactor R-101, hold H-102, filling F-201, QA-301, warehouse WH-401 and fictional dispatch DS-501. Adds no renderer or camera controls of its own. Four optional explicit camera views, stationary fictional role figures, tank level, schematic material paths, agitation pose, filling markers, reviewed training QA stock/dispatch markers, and optional readable DOM overlay. Stations expose P&ID-style IDs and qualified tag links in `userData`.
- `twin3d.test.mjs`, `TEST_RESULTS.txt` — run Node offline tests (no dependency install). 31/31 passed in cloud Node v24.24.0. Tests use strict pure mappings and a minimal Three.js API stub, not real WebGL. Actual Three.js rendering and Windows V2 FPS/frame time remain unverified.

## Integration after Windows V2 bridge proof

1. Back up V2; do not replace its existing 3D model or native CODESYS project. Run and prove existing V2 simulator's exact runtime identity and observed heartbeat; prove native HMI and browser commands refer to the same PLC simulator. Set the expected runtime explicitly only from this verified bridge. If no proof, use `SYNTHETIC_FIXTURE` only for offline tests and don't call it live.
2. Copy this directory alongside the existing HTML/ES-module assets (leave paths intact when importing). Reuse the running Three import, renderer, scene and camera. **Do not add a second render loop.** Choose an unoccupied host-scene origin or use the add-on in a separate optional inspection view. The schematic coordinates are arbitrary units, not a surveyed plant model. Existing V2 geometry remains untouched.
3. Bind to the coherent actual observation payload already collected by the V3 integration adapter. The add-on accepts the flat V3 snapshot or the qualified-tag envelope:
   ```js
   // Interface example only; actual runtimeId comes from tomorrow's verified bridge.
   import { mountFactoryLayer } from './addons/twin3d/factory-layer.mjs';
   const layer = mountFactoryLayer({
     THREE, scene, camera, controls,
     expectedRunId: verifiedRuntimeId,
     expectedSource: 'PLC_BRIDGE',
     origin: [25,0,0], // example: inspect existing scene before selecting offset
     overlayHost: document.querySelector('#seiytron-optional-status'),
     showRoles: true
   });
   // Call inside the existing trusted observation delivery/subscriber:
   layer.update(observedSnapshot); // uses real Date.now() for aging
   // Call from host existing UI refresh (e.g. each 250ms even if fetch fails):
   layer.tick();
   // Call only when a matching trusted local ledger response is received:
   layer.updateWarehouse(ledgerOverview,{receiptMs: Date.now()});
   // Call only in a user-selected camera view:
   layer.selectView('PROCESS');
   // On tab/scene replacement:
   layer.dispose();
   ```
   For envelope input:
   ```js
   {run_id: verifiedRuntimeId, captured_ms: actualCaptureEpochMilliseconds,
     quality: 'GOOD', source: 'PLC_BRIDGE', tags: {...actualTypedQualifiedTags}}
   ```
   These are interface templates, not literal generated evidence. Actual capture times must come from the adapter and tags from a coherent native snapshot. A bridge reconnect keeps run ID if the same runtime continues; when PLC restart is independently proven, dispose/rebind explicitly to a new run ID. Do not reset the guard on every fetch/retry. The source mode is a label, not authentication: the overlay permanently states origin needs separate verification. Never hard-code `GOOD`, switch bridge modes, invent timestamps, augment absent tags or use recorded historical data as live.
4. Warehouse overview is the existing `operations.Ledger.overview(run,batch)` object received from the trusted **local** service. The add-on checks runtime, batch, recipe, source, training-only, QA disposition, stock reconciliation, terminal filled count and presence of report digest. The receipt timestamp is local reception time, not proof of report origin or event timestamp. This component does not verify the report hash or sign it; do that in the service/adapter. If inventory unavailable, use UNKNOWN and never derive stock from a fill count. Stale source or matching report failure keeps prior evidence frozen or current inventory unknown; no dispatch action lives in this component. QA and logistics remain human-reviewed training functions controlled by the separate operation model.
5. Camera enum: OVERVIEW / PROCESS / FILLING / LOGISTICS. Selection is explicit; telemetry updates never alter the host camera. Invalidation mutes phase/path indicators, freezes last accepted vessel fill/pose/markers, and marks the observation FROZEN. Mount initial state has no values or markers. No autonomous animation is running, so stale source really cannot predict production.
6. Render/profiling acceptance on user's PC: verify actual Three import API compatibility; check no new console errors after mount/dispose; confirm the optional group is placed outside V2 model; compare raw vessel liters and count with native VISU and exact same observed snapshot; START from native then browser STOP if authorized in isolated simulator; immediately verify stale after stopping bridge (3 seconds + UI polling interval). Test two snapshots with different identities (must fail closed), and released training stock only after actual observed batch/QA proof in ledger. Compare renderer.info render calls and memory, capped frame/viewport settings and actual FPS on Windows RTX 3050; disable add-on/shadows/role figures if host performance regresses. No installation or external network required.

## Honest mapping / visual conventions

| Element | Source | Meaning / limitation |
| --- | --- | --- |
| Reactor liquid | `GVL_Seiytron.rReactorVolume_L` | Model nominal capacity 800 L; visible fluid exaggerated to selected 20/40/60 L recipe-relative graphic scale for legibility. Overlay reports both exact observed liters and true nominal model fill %. |
| Holding liquid | `GVL_Seiytron.rHoldingVolume_L` | Model nominal 1000 L; same separate recipe-relative display convention. Unknown recipe = no liquid graphic, not zero volume. |
| Agitator | `rAgitatorRPM`, `rSimClockSec` | Derived discrete illustrative pose, **not a shaft-angle sensor** or independently integrated clock. Observed RPM itself displayed. All poses hold after stale. |
| Raw-A/B, transfer, filling, cleaning paths | `iState`, `xPermit`, `xLocked`, fault masks | Green indicates corresponding phase with observed permissive healthy; not observed valve opening/pump speed or actual flow. Explicitly not direct device feedback (the baseline tag map lacks these feedback tags). Raw supply tanks do not display inventories. CIP water isn't modeled in existing PLC. |
| Filled markers | `udiFilledUnits` | One marker per up to 10 observed finished demonstration units; exact count in overlay. Marker count never represents QA release. |
| Stock/dispatched markers and QA indicator | matching training `Ledger.overview` | Released, available, dispatched and held quantities/disposition from local ledger only. Missing report displays UNKNOWN. One crate/box marker up to 10 units. No real sales, shipment, exact palletization, label, physical quality testing, or regulatory compliance. |
| Static robot-like worker figures | procedural geometry | Fictional operator/QA/warehouse role stations. Not observed employees or forecast workload. |
| P&ID and camera | schematic layout | No physical survey, pipe dimensions, quantities or product flow rates are claimed. |

Sources: saved native `FB_VirtualPlant.implementation.st` (capacities 800/1000 L and inert-liquid model), `FB_Agitator.implementation.st` (600 rpm model limit), `PRG_Seiytron.implementation.st` (phase commands and exact recipe capacities), `E_BatchState.st`, V3 `tag_map.json` and `operations.py`. This component is visual only and does not supersede native PLC interlock/fault logic.

## Resource envelope (measured stub inventory, not GPU benchmark)

- 135 owned Mesh objects (including 36 hidden/capped markers and 17 pipe segments), 3 shared geometries, 22 materials, 0 textures, 0 lights, 0 renderers. Cylinders 16 radial segments, cone 12. No shadow maps, postprocessing, file loads, WebSocket, requests or independent timers.
- Set `showRoles:false` for fewer meshes. In host, use existing 250ms status refresh for `tick` and process updates only on observed snapshots. No per-frame DOM work is needed; do not call `tick` every rendering frame. Renderer stays host-owned.
- Call dispose before a new run or view teardown: removes only the added group and panel, disposes only its owned materials/geometries. Existing scene intact.
- In real runtime, actual renderer FPS, GPU/VRAM/battery consumption must be measured separately with the add-on on/off. The test harness does not measure these.

## Repeat offline tests

From the staging root:
```powershell
node --test addons/twin3d/twin3d.test.mjs
```
No npm install. Real Three.js module was unavailable in the cloud; therefore all visual object tests use a minimal API stub. Rendering, runtime identity, existing live 3D bridge compatibility, HMI handshake and measured GPU performance are **not yet verified**.
