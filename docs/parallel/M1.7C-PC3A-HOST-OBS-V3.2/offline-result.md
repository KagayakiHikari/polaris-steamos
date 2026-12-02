# M1.7C-PC3A-HOST-OBS-V3.2 — Offline result

Date: 2026-09-24  
Scope: HOST/OFFLINE ONLY. No live USB/PnP scan, phone, Fastboot, COM, transition, driver/network, UFS, or NFS operation was performed.

## Outcome

Classification: **M1.7C-PC3A-HOST-OBS-V3.2 COMPLETE — REMOVAL TRACKING + PARENT/CHILD ENRICHMENT READY**.

Project classification: **PC3A FUNCTIONAL PASS / HISTORICAL OBSERVABILITY PARTIAL**. This is a retrospective project classification from the already accepted PC3A-R4 live evidence plus this offline observer repair; it is not a new live test. The historical PC3A-R4 log did not independently record device-removal events or the separate composite parent/interface hierarchy.

## Implementation

- V3.1 is preserved unchanged. V3.2 is a new observer script with independent FAST_A (PnP), FAST_B (CIM), and asynchronous Enricher processes.
- The prior boolean `seen` value versus record-valued removal predicate was reproduced. V3.2 keeps full last-known device records and diffs each current snapshot against the previous active set, emitting `ADD`, `PRESENT`, and `REMOVE`. Removal records carry cached InstanceId, VID/PID, friendly name, class, COM, parent, and first/last-seen metadata.
- FAST_A/B use independent state and append spools. Enricher property lookups and driver metadata queries occur asynchronously and cannot synchronously block either capture process. An absent device is marked `ENRICHMENT_DEVICE_GONE`; raw ADD/REMOVE records remain intact.
- Enrichment collects Parent, Children, Class, ClassGuid, EnumeratorName, HardwareIds, CompatibleIds, Service, FriendlyName, Status, ProblemCode, ContainerId, LocationPaths, BusReportedDeviceDesc, and DeviceDesc. INF, provider, and version are attempted opportunistically.
- The hierarchy parser follows PnP Parent links, supports both a separate ACM interface plus COM child and a combined MI_00 Ports/COM node, and distinguishes D004 parent, MI_00 ACM/COM, and MI_02 RNDIS. Enriched snapshots are emitted to `observer-v3.2-topology.log`.
- Observer workers have no fixed duration/count exit. Explicit STOP is the only normal termination path; all exits record reason, timestamp, and code. Gate mode checks A/B process liveness plus heartbeat/sample freshness, then writes a gate result. The gate-to-simulated-command interval was measured.

## Offline validation

All entries below were actually run on synthetic fixtures. PnP property enrichment was not run against a live device.

| Check | Result | Evidence |
|---|---|---|
| V3.1 removal defect reproduced | PASS | V3.1 boolean map cannot satisfy record-valued removal predicate |
| FAST_A full sequence removal/re-add | PASS | 20/20 iterations; 0 missed removals; cached metadata retained |
| FAST_B full sequence removal/re-add | PASS | 20/20 iterations; 0 missed removals; cached metadata retained |
| D001 remove/recovered add; D004 parent, MI_00 COM14, MI_02 RNDIS | PASS | fixture event sequence and hierarchy records |
| Parent/child topology parsing | PASS | parent links recover D004 → ACM → COM14, and D004 → MI_02 RNDIS |
| Combined MI_00 Ports/COM node | PASS | one node is classified as both ACM interface and COM port |
| Required enrichment schema and device-gone case | PASS | async synthetic enrichment and `ENRICHMENT_DEVICE_GONE` fixture |
| Parent-first hierarchy removal | PASS | all removals retain last-known child-to-parent association |
| Enricher blocked for 20 seconds | PASS | during a 3-second observation slice: FAST_A 44 samples, FAST_B 44 samples |
| Enricher crash isolation | PASS | FAST_A 11, FAST_B 11 samples while injected Enricher crash was logged |
| A/B process death readiness gate | PASS | killing either worker caused gate rejection |
| Gate-to-simulated-trigger | PASS | 25–40 ms across quick regression runs; final full run recorded 39 ms |
| 10-minute worker lifetime + explicit stop | PASS | final full run 605.8 seconds; all processes stayed alive and exited explicit STOP/code 0 |
| FAST_A capture/diff cost | PASS | final full synthetic four-node fixture: p50 0.528 ms, p95 0.649 ms, max 1.854 ms; excludes OS PnP query latency |
| PowerShell parser | PASS | zero parser errors |
| Frozen PC3A image | PASS | 13,918,208 bytes; expected SHA-256 unchanged |

## Scope limits

The p95 figure measures the synthetic record/diff path, not end-to-end Windows PnP enumeration latency. No live D004 hierarchy or current Windows property values were queried. This work repairs and tests observer behavior offline; it adds no new PC3A device evidence and does not test PC3B.

## Artifacts

- `artifacts/pc3a-observer-v3.2.ps1`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3.2-VERIFIED/`
- `logs/m1.7c-pc3a-host-obs-v3.2-offline.log`
- V3.1 remains at `artifacts/M1.7C-PC3A-HOST-OBS-V3.1/` with its recorded hash unchanged.

Recommended next task: **M1.7C-N1R3A3-PC3B — ADD RNDIS TO PROVEN D004 TRANSITION WITH OBSERVER V3.2**.  
Executed: **NO**.
