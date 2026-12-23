# SEIYTRON | Production Console operator guide

## Start and inspect
- Native project: SEIYTRON_Industrial_HMI_V3_Production_Final.project. Previous candidates and original V2 remain preserved.
- For the real built-in CODESYS simulator plus local browser, run Start_SEIYTRON_V3.ps1. It waits for a native RUN session and the read-only ledger. Open http://127.0.0.1:8771/ (control/digital twin) or http://127.0.0.1:8770/ (batch records). If no coherent native values, the interface freezes. No browser-only fallback.
- Source_Code_Production_Final/source_manifest.json and files are native exports. Open SEIYTRON_Source_Explorer.html to browse all 51 text exports offline even while the PLC runs.
- CODESYS IDE scripting is a **modal operation** in this installed version. The running script disables menu/editor controls; the project is not encrypted. The browser reads actual PLC state; it cannot restore unlocked native operation without changing communication architecture.
- Before editing, finish or safely stop/reset the simulated process, unlock plan if appropriate, then run Open_Native_Editor.ps1. Native CODESYS offline editing starts; the local browser is stale. Do not launch two independent simulations and expect mirroring.
- To restore same-runtime browser control, close the offline editor and run Start_SEIYTRON_V3.ps1 again. Native WebVisu and independently interactive CODESYS editor + browser need a separately configured authenticated CODESYS Control Win target/OPC UA setup and validation. That setup was not verified; no credentials or historic Conveyor runtime modified.
- Attach_To_Already_Running_PLC.py is an optional **unverified** manual attachment workflow using CODESYS Tools > Scripting > Execute Script File, not a guarantee of concurrent native editing. If it runs a modal script, the same limitation applies.

## Production plan
Select a fictional inert training SKU and a target divisible by 40, between 40 and 12,000 units. The process model is 0.5 L per unit, A:B=60:40. For N units A = 0.3N L, B = 0.2N L. A and B are inert simulated components, not actual drug ingredients.
- Check materials to calculate requirements from the actual coherent native inventory.
- Lock plan: the PLC itself checks target and stock and maintains counts/remaining. The supervisor accepts only verified readback; each batch must be explicitly started.
- The scheduler uses the largest available 120/80/40-unit recipe to decompose the target exactly. No automatic start. For 200 units: 120+80, A=60 L, B=40 L.
- Set simulated stock only when idle and no locked/held plan. Both entries are stock setpoints, not additions; range 0–2000 L per component. The native PLC must acknowledge actual readback.
- No real pharmaceutical product formulations, substitutions or real factory certification. All simulated workers, dealers, production targets and geometry are academic modeling assumptions.
- STOP/RESET do not imply product release. The core ledger must observe actual batch start/terminal data without gaps, no faults, and its QA criteria. If evidence is incomplete the supervisor refuses to credit the batch. Never manually mark an unverified batch as passed.
- Operator sound: click Sound ON for opt-in state-transition tones. No audio until explicit user gesture. No indefinite alarm loop.

## 3D and charts
The ratios, meters and chart samples use the same coherent native latch. Plant geometry is an expanded schematic, not a CAD drawing or installation blueprint. The apparent pipe length and conveyor are neither surveyed nor time-of-flight models. Level graphic in recipe scale magnifies 20/40/60 L for visual clarity while preserving actual litres; toggle nominal capacity for 800/1000 L vessels. Raw tanks use 2000 L nominal capacity. Native interval volume change is derived flow, not a separate sensor. Chart time labels are local observation time. The 50 fictional catalog products use the same validated process model.




## Two clean workspaces
- CONTROL ROOM: default 3D process floor, rounded state buttons, production target lock, material entry, actual state and summary. View switches include overview, top, reactor and filling. Notes are collapsed.
- LIVE ANALYTICS: four independent trend charts, optional native flow and modeled energy charts, range choice, actual CSV export, diagnostics, optional plan archive. History retains up to 600 observed native snapshots per browser session, never synthesizes missing values. A different runtime clears browser history.
- PLC source and Batch reports links remain available in both workspaces. Double-click START_SEIYTRON.cmd for local live mode; OPEN_NATIVE_EDITOR.cmd stops a safe idle/unlocked bridge before opening editable source; VIEW_SOURCE.cmd opens the actual source export without stopping the live simulator.
- Held plan recovery requires confirmed native IDLE, explicit reason and native unlock acknowledgement. The archived record separates native completed count from credited evidence. Normal unlock preserves successful or incomplete plan metadata. No QA override.

The built-in simulator/observer session is bounded to two hours. Restart explicitly in idle/unlocked state when needed; old run evidence remains in the SQLite ledger. No automatic restart or hidden production command.

Connect PLC / Reconnect verifies two fresh observations from the same existing native simulator with an advancing heartbeat. It cannot start a closed backend from a browser and does not create a separate simulation. Start START_SEIYTRON.cmd first if the backend or native bridge is closed.
