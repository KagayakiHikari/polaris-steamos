# M1.7C-N1R3A initial D001 rescue control-flow diagnostic

Date: 2026-09-22

## Scope

Offline-only audit and rebuild after N2A-R4 showed D001 enumeration on COM13
but no rescue prompt or `RESCUE_ALIVE`. No device, Fastboot, COM, UFS, driver,
network, or persistent-device operation was authorized in this phase.

## Root cause boundary

The static comparison found one relevant rescue-path change between proven
M1.3B and N1R3. M1.3B launches the USB session as:

```sh
setsid /bin/sh /init --usb-session
```

N1R3 changed this to:

```sh
/bin/sh /init --usb-session
```

The N1R3 supervisor itself is detached with stdin `/dev/null`, stdout and
stderr redirected to its RAM log, and the init shell continues after the `&`.
Therefore `INIT BLOCKED BY FOREGROUND SUPERVISOR` is **not confirmed**. The
lost `setsid` ordering is the highest-priority control-flow regression and is
the repair applied here. The exact runtime failure mechanism remains
unproven because no D001 shell or boot trace was available in N2A-R4.

## Repair

N1R3A restores the proven `setsid`-before-`ttyGS0` ordering, restores the
M1.3B-style USB-session flow, and adds an explicit `RESCUE_ALIVE` marker.
The detached N1R3 supervisor, D004 ACM+RNDIS layout, 45-second worker window,
60-second watchdog, locks, and fallback logic are reused unchanged.

The initramfs now records `/run/m1.7c-boot-trace.log` with init, supervisor,
D001, rescue-worker, and PID1 milestones. The trace is RAM-only.

## Offline validation

- New init shell syntax: PASS.
- Detached supervisor and init continuation: PASS.
- Rescue worker reachability and respawn mock: PASS.
- Supervisor-exit mock: PASS.
- Idle D001/no-trigger mock: PASS.
- `RESCUE_ALIVE` ordering check: PASS.
- Existing supervisor fault suite: all seven cases PASS.
- newc, gzip, boot header, kernel payload, and SHA256SUMS: PASS.

## Candidate

```text
Path: artifacts/M1.7C-N1R3A/boot-m1.7c-n1r3a-rescue-fixed.img
Size: 14,475,264 bytes
SHA-256: dbb1880703fac92ead97746d1c9f2921e72b2ed6e489b04800b4f1f20462c831
Raw cpio: 5,686,272 bytes
Compressed initramfs: 2,368,635 bytes
Kernel SHA-256: 48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408
Config SHA-256: e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678
```

The N1R3 artifact was not overwritten. No live test was performed.

Classification: **M1.7C-N1R3A COMPLETE — INITIAL D001 RESCUE CONTROL FLOW REPAIRED**
