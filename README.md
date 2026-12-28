# SEIYTRON — Industrial Process Automation Digital Twin
**Prince Kumar · Electrical Engineering · Sandip University, Nashik**

An educational inert-liquid process simulation that links a native CODESYS PLC, a guarded local control bridge, a browser 3D plant, production planning and evidence-led batch analysis. This repository showcases original software engineering artifacts, actual observed simulation results, and known limitations.

![Verified browser control room](Screenshots/01-hardened-control-room.png)

## Engineering scope
- CODESYS V3.5 SP22 Patch 5 built-in simulator. Native batch sequence, flow, thermal model, 0.5 L filling, fault/interlock logic and CIP concepts.
- 20/40/60 L reference recipes produce 40/80/120 modeled containers. Fifty fictional training SKUs; no real medication recipes or manufacturing specification.
- Three.js process schematic synced to coherent native telemetry. Start/stop/pause/resume/reset and production-plan lock; stale or disconnected data freezes animation and inhibits commands.
- Independent live trend panels, modeled energy, interval-derived flow, local batch historian, production-order archive and simulated QA disposition.
- Loopback-only backend with bounded transport retry, session identity, coherent heartbeat checks, historical evidence integrity and refusal to invent missing samples.

```mermaid
flowchart LR
 A[CODESYS native PLC simulator] --> B[Guarded local bridge]
 B --> C[Coherent snapshots]
 C --> D[Loopback browser control room / 3D]
 C --> E[Read-only observer / SQLite]
 E --> F[Batch evidence and analytics]
 D --> G[Validated command mailbox]
 G --> B
```

## Verified results
| Test / evidence | Observed status |
|---|---|
| Deterministic hardened checks | 42 passed |
| Windows transport checks | 7 passed |
| Existing regression rerun | 68 passed |
| Isolated HTTP / browser checks | 15 passed |
| Isolated native process terminal outcomes | 6/6 correct; 4 clean evidence, 2 held |
| Additional patched-reader retest | 40 units at 1x, 151.19 s, mass error 0.000007629395 L; eligible pending simulated QA |
| Hardened native startup | actual heartbeat advanced 13 to 25; native read 149 ms; historian ready |
| Live browser renderer | verified same native run and latch |

The 528-case register aggregates recorded evidence categories and is not a claim of 528 unique native batch runs. The prior 80-unit terminal result remained held because a real evidence gap exceeded three seconds; no retroactive release or credit. The separately tested six-scan cadence candidate was **not activated**. Earlier and current test groups are reported separately, not aggregated as independent test totals.

![Live analytics](Screenshots/02-hardened-analytics.png)

## Restore and run

**[Verified restore guide and file checksums](RESTORE.md).** The exact final native project is independently verified in an access-restricted GitHub backup, not in this public clone. Public ST exports match the retained final local source byte-for-byte.
This public-safe source staging does **not** include the opaque native binary pending ownership and hidden metadata review. Its verified native SHA-256 is `c6538091a267e68a86c2f716af3166869a01c6c79f6a63bfa458ec4e0f4cce82`. Obtain the authorized unchanged file from the retained private restore bundle, verify its hash, and place it in `Industrial_HMI_V3_Accuracy/SEIYTRON_Industrial_HMI_V3_Production_Final.project`. Structured Text exports cover 51 native source text files; a native ladder/visualization structure is not fully reconstructible from text alone. The native file is necessary for exact restoration.

The reviewed original launcher expects the project root at `D:\Project\Seiytron`, and CODESYS at `D:\Project\CODESYS 3.5.22.50\CODESYS\Common\CODESYS.exe`. Use the licensed local installation and Python. Restore into a separate backup location first, never overwrite active data. When running at the expected root with an authorized native file, create an empty `Industrial_HMI_V3_Accuracy\ipc` directory and follow [HARDENED_GUIDE](Industrial_HMI_V3_Accuracy/HARDENED_GUIDE.md) to start only the local simulation. Nothing starts a batch automatically. Open `http://127.0.0.1:8771/` only on the local computer after the native run and fresh historian are confirmed. Shut down cooperatively; do not force-close the IDE.

The source archive intentionally omits operational SQLite ledgers, raw IPC snapshots, logs, hidden caches and prior candidate copies; retain those privately in the original restore ZIP. For offline evidence checks use the test files in the archived folder structure. Thresholds, hardware dependencies and Windows-specific paths are unchanged. No GitHub Actions start a PLC.

## Evidence and documentation
- [Hardened runtime validation](Industrial_HMI_V3_Accuracy/Hardened_Validation.md)
- [Native source manifest](Industrial_HMI_V3_Accuracy/Source_Code_Production_Final/source_manifest.json)
- [Genuine screenshots](Screenshots/) — 29 captured or redacted browser images, including [four earlier Live3D browser captures](Screenshots/Historical_Live3D/README.md); no native CODESYS GUI capture claim.
- [Engineering diagrams](Diagrams/README.md) — process flow, architecture, control, telemetry, sequence, and mass/energy evidence.
- [Testing index and validation register](Testing/README.md) — actual recorded 528-case register and native trace CSVs.
- [Project overview/carousel](Media/SEIYTRON_LinkedIn_Project_Carousel.pdf) — visually reviewed portfolio presentation.
- **[Complete 145-page technical report (PDF)](Documentation/SEIYTRON_Industrial_Technical_Report.pdf)** and [editable Word report](Documentation/SEIYTRON_Industrial_Technical_Report.docx). Includes 47 figures, 64 tables, the 51 final Structured Text exports, and exact code/technical appendices.
- [Local stage verification](Documentation/LOCAL_STAGE_VERIFICATION.md) — 117 Python and 19 Node regression checks passed before release packaging.
- [Publication review gates](PUBLICATION_GATES.md)

## Limitations
Software-only academic simulation, not a deployed industrial system, safety-rated controller, actual pharmaceutical manufacturing process, GMP validation or certified CAD model. No independent concurrent native GUI or authenticated external WebVisu/SCADA verification. Historical benchmarks are descriptive rather than predictive AI. Windows scheduling and future transport gaps cannot be guaranteed away; the evidence guard must continue to hold affected records.

Original author-owned application software is provided under the [MIT License](LICENSE), subject to the [scope and third-party notices](LICENSE_SCOPE.md). Third-party Three.js retains its accompanying license; CODESYS installation and runtime components are not redistributed.

## Technical report and new-PC SOP (v1.0)

[Technical report & SOP (PDF)](Documentation/SOP_v1.0/SEIYTRON_Technical_Report_and_SOP_v1.0.pdf) · [GitHub-readable SOP and Mermaid flowchart](Documentation/SOP_v1.0/SEIYTRON_Technical_Report_and_SOP_v1.0.md) · [Supplement SHA-256 checksums](Documentation/SOP_v1.0/SHA256SUMS.txt).

The revised documentation uses recorded repository evidence, distinguishes historical and native/browser simulation results, and does not claim a fresh runtime or physical deployment. Existing engineering reports and restore artifacts remain unchanged.


## Professional engineering portfolio

- [Professional report (PDF)](Documentation/Professional_Portfolio/Professional_Report.pdf) — engineering problem, architecture, implementation, calculations, documented simulation and evidence.
- [Professional presentation (PowerPoint)](Documentation/Professional_Portfolio/Professional_Presentation.pptx) — editable slides with native fade transitions.
- [Professional portfolio SHA-256 checksums](Documentation/Professional_Portfolio/SHA256SUMS.txt).

The files reproduce recorded project evidence; conceptual figures and unverified cases remain explicitly distinguished. Original project source, historical technical reports and SOP remain unchanged.


## Reproduction reference index

Virtual inert-liquid only; guarded local bridge; no real pharmaceutical production.

- Tracked visual or source artifact: [Diagrams/Native_Trace_Six_Channels.png](https://github.com/iamprince3/SEIYTRON/blob/6798010d772afddba6f287f59952ccd200ad4cc8/Diagrams/Native_Trace_Six_Channels.png)
- Tracked visual or source artifact: [Screenshots/04-previous-native-state-20.png](https://github.com/iamprince3/SEIYTRON/blob/6798010d772afddba6f287f59952ccd200ad4cc8/Screenshots/04-previous-native-state-20.png)
- Tracked visual or source artifact: [Screenshots/05-previous-native-state-40.png](https://github.com/iamprince3/SEIYTRON/blob/6798010d772afddba6f287f59952ccd200ad4cc8/Screenshots/05-previous-native-state-40.png)
