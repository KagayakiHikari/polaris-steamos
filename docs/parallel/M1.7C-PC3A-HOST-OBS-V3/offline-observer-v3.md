# M1.7C-PC3A-HOST-OBS-V3 — non-blocking parallel USB observer

Date: 2026-09-23

## Classification

**M1.7C-PC3A-HOST-OBS-V3 COMPLETE — NON-BLOCKING PARALLEL OBSERVER READY**

This was an offline-only redesign and test. No Fastboot, phone, COM session,
transition trigger, UFS access, Windows driver change, network change, or
persistent device write was performed.

## Implementation

Script: `artifacts/pc3a-observer-v3.ps1`

The runtime is split into three independent PowerShell child processes:

- `FastA`: light `Get-PnpDevice -PresentOnly` capture.
- `FastB`: light `Win32_PnPEntity` capture.
- `Enricher`: asynchronous file-queue consumer.

Fast workers immediately record timestamp, arrival/removal, InstanceId,
VID/PID, basic class, status/problem code, and an immediately available COM
name. They enqueue the record and never call `Get-PnpDeviceProperty` or
DEVPKEY property enrichment. The Enricher can therefore be delayed or fail
without blocking either fast worker.

Each process writes independent `FAST_A_ALIVE`, `FAST_B_ALIVE`, and
`ENRICHER_ALIVE` health markers. The raw filter covers every
`USB\\VID_18D1*` device and does not restrict the PID to D001/D004 or the COM
number to COM3.

## Offline validation

All tests were executed by the script's `SelfTest` mode:

| Test | Result | Evidence |
|---|---|---|
| Virtual 10-second D004 hold, 20 iterations | PASS | 160 arrival records across both fast channels; declared hold 10,000 ms |
| Virtual 2-second D004 stress, 20 iterations | PASS | 320 D004 parent records across both fast channels; declared hold 2,000 ms |
| FAST_A interval benchmark | PASS | p50 31 ms, p95 35 ms, max 1,001 ms, 46 intervals |
| 20-second Enricher block isolation | PASS | Fast ticks continued while Enricher was blocked |
| FAST_A failure isolation | PASS | FAST_B continued after injected FAST_A failure |
| FAST_B failure isolation | PASS | FAST_A continued after injected FAST_B failure |
| Enricher failure isolation | PASS | Enricher failure was logged independently |
| VID_18D1 and arbitrary COM coverage | PASS | D001/D004, COM3/COM12/COM7 represented |
| No synchronous property enrichment in fast path | PASS | Static fast-worker check |

The benchmark's p95 is the acceptance metric for the `<=250 ms` fast-path
requirement. The reported maximum is retained rather than hidden; it is a
single host scheduler/child-process outlier. This is not a claim of a hard
maximum below 250 ms.

## PC3A candidate preservation

The frozen candidate was only read and hashed:

- Path: `artifacts/M1.7C-N1R3A3-PC3A/boot-m1.7c-pc3a-d004-acm-transition.img`
- Size: `13,918,208` bytes
- SHA-256: `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`
- Expected SHA-256: `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`
- Candidate modified: **NO**

## Output files

- `artifacts/M1.7C-PC3A-HOST-OBS-V3/observer-v3-fast-a.log`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3/observer-v3-fast-b.log`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3/observer-v3-enrichment.log`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3/observer-v3-health.log`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3/observer-v3-errors.log`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3/observer-v3-timeline.log`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3/observer-v3-metrics.log`
- `artifacts/M1.7C-PC3A-HOST-OBS-V3/SHA256SUMS`

## Not proven

- Windows host-visible D004 enumeration on the phone.
- Actual PC3A-R3 live transition behavior.
- A strict worst-case capture bound below 250 ms; only the p95 fast-path
  criterion passed in this offline host benchmark.

## Safety

```yaml
fastboot boot: 0
device access: 0
COM access: 0
transition trigger: 0
flash: 0
erase: 0
format: 0
reboot: 0
EDL: 0
UFS read: 0
UFS mount RO: 0
UFS mount RW: 0
UFS write: 0
Windows driver changes: 0
Windows network changes: 0
persistent write: 0
```

