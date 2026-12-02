# M1.7C-PC3A-HOST-OBS-AUDIT

Date: 2026-09-23

## Classification

**PREVIOUS OBSERVER LIFETIME BUG CONFIRMED — OBSERVER V2 READY**

This was HOST/OFFLINE ONLY. No Fastboot, device, COM, transition, driver,
network, UFS, or candidate operation was performed.

## Previous observer audit

Previous script: `artifacts/observe-pc3a-usb.ps1`.

- Start evidence: first timeline snapshot at `2026-09-23T00:22:21.7040076+08:00`.
- Lifetime: fixed `75` seconds.
- Direct stop timestamp: **NOT CAPTURED**; there was no end marker.
- Scheduled stop from the script: approximately `00:23:36.704+08:00`.
- Trigger evidence file creation: `2026-09-23T00:23:47+08:00`.
- Trigger timestamp in the serial evidence itself: **NOT CAPTURED**.
- The trigger evidence was therefore created approximately 10 seconds after
  the observer's scheduled end.
- Poll mechanism: sequential `Get-PnpDevice -PresentOnly` plus a `250 ms`
  sleep after each query.
- Measured query duration on the same host: approximately `369–590 ms`.
- Effective active poll cadence: approximately `619–840 ms` per loop.
- Filter: `VID_18D1&PID_D00[14]` instance IDs, or `Ports` devices whose
  FriendlyName matched `COM\d+`.
- No fixed COM3 filter was used.
- D004 parent would have matched the previous PID filter: **YES**.
- D004 ACM child with a COM name would have matched the Ports/COM filter:
  **YES**.
- Hardware IDs, Compatible IDs, Service, raw PnP properties, and event records
  were not collected.
- Errors were suppressed with `-ErrorAction SilentlyContinue`.
- No stderr/error log, observer heartbeat, or explicit stop marker existed.
- Only changed formatted snapshots were written; no raw snapshot was saved.

## Can the old observer miss a ten-second D004 hold?

**YES, due to lifetime coverage.** The configured active poll cadence was much
shorter than ten seconds, so cadence alone is not the demonstrated defect. The
observer was scheduled to stop before the trigger evidence was created. A ten-
second D004 interval beginning after that stop could be missed completely.

Even during its active lifetime, the old observer could not distinguish a stale
`PresentOnly` result from a real stable device because it did not preserve raw
query errors or event data.

## Timeline correlation

Absolute host timestamps are available only for the first observer snapshot and
file creation metadata. Device timestamps are relative ordering only because
the rescue environment reported a 1970-based clock.

```text
T0  00:22:21.704  first host D001/COM3 snapshot
T1  ~00:23:36.704  previous observer scheduled lifetime end
T2  00:23:47       trigger evidence file created; exact command time NOT CAPTURED
T3  device-local    D004_REQUEST_ACCEPTED
T4  device-local    D001_UNBINDING
T5  device-local    D004_BINDING / D004_ACM_ACTIVE
T6  device-local    D004_HOLD
T7  device-local    D004_UNBINDING
T8  device-local    D001_RESTORING
T9  device-local    D001_RECOVERED / D001_READY
T10 host final      D001/COM3 observed after recovery
```

The old host timeline contains only the initial D001/COM3 snapshot. It does not
prove that D004 failed to enumerate; it proves the observer was not covering the
trigger window.

## Observer V2

File: `artifacts/pc3a-observer-v2.ps1`.

Channel A:

- `Get-PnpDevice -PresentOnly` plus `Get-PnpDeviceProperty`.
- Captures every `USB\VID_18D1*` device without restricting PID.
- Independently captures all `Ports` devices, regardless of COM number.
- Records InstanceId, HardwareIds, CompatibleIds, FriendlyName, Class, Service,
  Status, and ProblemCode.

Channel B:

- Independent `Get-CimInstance Win32_PnPEntity` snapshot/diff path.
- Filters `PNPDeviceID USB\VID_18D1*` and `PNPClass=Ports`.
- Records equivalent identity, driver, status, and ProblemCode fields.

Default polling interval: `200 ms`, configurable only within `100–250 ms`.
Observer lifetime is configurable; there is no fixed 75-second cutoff.

Raw outputs:

- `usb-observer-v2-raw.log`
- `usb-observer-v2-events.log`
- `usb-observer-v2-timeline.log`
- `usb-observer-v2-errors.log`

The errors log contains `OBSERVER_ALIVE` once per second, plus start, stop,
query-error, and exception records.

## Synthetic self-test

The V2 parser was tested offline with D001, removal, D004 parent-only,
delayed D004 ACM child on COM12, ProblemCode 28, zero-device snapshot, and
D001 reappearance records. Both independent channel parsers were exercised.

```text
1 D001 present: PASS
2 D001 disappearance: PASS
3 D004 parent appears: PASS
4 delayed ACM child appears: PASS
5 arbitrary COM number: PASS
6 ProblemCode preserved: PASS
7 zero-device snapshot: PASS
8 D001 reappears: PASS
9 raw snapshots preserved: PASS
10 channel B D004 parent: PASS
11 channel B arbitrary COM: PASS
12 dual-channel raw records: PASS
13 errors preserved: PASS
14 heartbeat marker: PASS
15 self-test end marker: PASS
```

Observer V2 was not run against the phone in this task.
