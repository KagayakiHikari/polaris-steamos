# M1.7C-PC3A-HOST-OBS-V3.1 — Offline result

Date: 2026-09-23
Scope: HOST/OFFLINE ONLY. No phone, Fastboot, COM, transition, UFS, network, or driver operation.

## Root cause and implementation

The V3 live failure was reproduced from the existing evidence: a fixed observer lifetime ended before the later transition trigger, and the Enricher shared one queue file with both fast workers. V3.1 changes the observer to three independent PowerShell processes:

- FAST_A: PNP fast capture, immediate basic event logging, private append spool.
- FAST_B: CIM fast capture, immediate basic event logging, private append spool.
- Enricher: independent readers for A/B spools; malformed items and Enricher failure are non-fatal to A/B.

The workers run until the parent creates the explicit STOP file. Every worker writes `EXIT_REASON`, `EXIT_TIMESTAMP`, and `EXIT_CODE`. There is no fixed duration or loop-count termination in the observer path.

The readiness gate checks both worker liveness, heartbeat/sample age `<= 1 s`, simulated/current D001+COM presence, writable logs, and the fatal-error marker. A failed gate records `TRIGGER_GATE_FAIL` and does not permit a trigger. A passed gate records `TRIGGER_GATE_PASS`; the test measured gate-to-command delay.

## Offline validation

| Test | Result | Evidence |
|---|---|---|
| Premature-stop root cause identification | PASS | `observer-v3.1-errors.log` |
| 10-minute observer lifetime | PASS | 600 seconds wall-clock; A/B/Enricher heartbeat logs |
| Explicit stop and exit markers | PASS | all three workers ended with `EXIT_REASON=EXPLICIT_STOP`, code `0` |
| 5-minute delayed-trigger simulation ×3 | PASS | each run waited 300 seconds; gate PASS at `03:18:03`, `03:23:04`, `03:28:05` |
| Gate-to-trigger delay | PASS | `37 ms`, `36 ms`, `34 ms`; maximum `37 ms` |
| Enricher blocked for 20 seconds | PASS | FAST_A produced `49` samples while blocked |
| Enricher crash isolation | PASS | FAST_A/B remained alive after injected Enricher failure |
| FAST_A death → gate fail | PASS | fatal observer marker refused gate |
| FAST_B death → gate fail | PASS | fatal observer marker refused gate |
| A/B independence and queue contention removal | PASS | separate spools and independent worker logs; no shared append/read queue error |
| Frozen PC3A candidate unchanged | PASS | size `13,918,208`; SHA-256 `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304` |
| Script parse / artifact package | PASS | `SHA256SUMS` and package review |

## Artifact identity

- Observer: `artifacts/pc3a-observer-v3.1.ps1`
- Observer SHA-256: `d9f1b1b552038087b757405b866f12493cdd4dc1f627cbabb3fb42a419988b3c`.
- Frozen candidate: `artifacts/M1.7C-N1R3A3-PC3A/boot-m1.7c-pc3a-d004-acm-transition.img`
- Candidate size: `13,918,208` bytes
- Candidate SHA-256: `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`

All generated logs, per-test directories, parameters, and checksums are under `artifacts/M1.7C-PC3A-HOST-OBS-V3.1/`.

## Boundary

This proves the host observer's offline lifetime, readiness-gate, and IPC isolation behavior. It does not prove Windows host enumeration of D004 on the phone; that remains the next live experiment.

Classification: **M1.7C-PC3A-HOST-OBS-V3.1 COMPLETE — LIVE LIFETIME + ATOMIC TRIGGER GATE + ENRICHER IPC FIXED**
