# M1.7C-N1R3A2 offline D001 diagnostic and positive control

Date: 2026-09-22
Scope: HOST/OFFLINE ONLY

## Root-cause classification

**SETSID/SESSION REGRESSION CONFIRMED BUT D001 LOSS NOT FULLY EXPLAINED**

The three-way comparison confirms that proven M1.3B launches the USB session
as `setsid /bin/sh /init --usb-session`, while N1R3 used
`/bin/sh /init --usb-session`. N1R3A restored `setsid`.

However, N1R3A's D001 creation and UDC bind are performed by the detached
supervisor before the rescue worker is launched. Therefore the `setsid`
change can explain the N1R3 shell regression as a plausible control-flow
problem, but cannot by itself explain N1R3A's complete absence of D001.
The D001 loss remains unresolved and may be nondeterministic or related to the
supervisor-owned early gadget path.

## Exact three-way ordering

### M1.3B

1. PID1 mounts proc/sysfs/devtmpfs/devpts and creates configfs path.
2. `usb_worker &` starts `setup_usb` in a child.
3. Child discovers UDC, loads ACM modules, creates gadget, writes `idVendor`
   `0x18d1` and `idProduct` `0xd001`.
4. Child creates `functions/acm.usb0`, links `configs/c.1/acm.usb0`, writes
   `UDC`, then waits for `/dev/ttyGS0`.
5. Only after that does the child execute `setsid /bin/sh /init --usb-session`.
6. PID1 remains in its console loop.

### N1R3

1. PID1 mounts pseudo-filesystems and configfs.
2. PID1 loads ACM modules and selects a UDC.
3. PID1 starts the supervisor in the background with stdin `/dev/null` and
   waits for `D001_READY`.
4. The supervisor creates and binds D001 through its `create_d001` function.
5. PID1 starts `usb_worker`.
6. The worker launches `/bin/sh /init --usb-session` without `setsid`.

### N1R3A

The N1R3 ordering is retained, but the worker launches
`setsid /bin/sh /init --usb-session`. RAM boot trace calls were added.

### N1R3A2-PC

The M1.3B ordering and D001 ConfigFS operations are reused directly. Only
non-stdout RAM trace calls and the rescue banner/marker differ. There is no
supervisor, RNDIS module, D004 trigger, watchdog, or state machine.

## setsid and shell audit

- Frozen rootfs packages `/bin/busybox` and the build adds `/bin/setsid` as a
  BusyBox symlink.
- Host offline invocation `/usr/bin/setsid /bin/sh -c 'exit 0'`: PASS.
- Host `/bin/sh` background-child continuation test: PASS.
- `set -e`: absent in all three init files.
- `trap`: absent in all three init files.
- `wait`: absent in all three init files.
- BusyBox ARM runtime execution itself: NOT DIRECTLY VERIFIED; no qemu-aarch64
  or host BusyBox was available. The packaged applet path and equivalent host
  semantics were verified.

## Positive-control candidate

```text
Path: artifacts/M1.7C-N1R3A2-PC/boot-m1.7c-n1r3a2-d001-positive-control.img
Size: 13,918,208 bytes
SHA-256: c0aa43bc4069312c99cc58e76d02257e478c37f51e85b17a92f2b95a54a2dce3
Raw cpio: 3,993,600 bytes
Compressed initramfs: 1,810,659 bytes
Kernel SHA-256: 48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408
Config SHA-256: e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678
```

The image contains only the M1.3B ACM module closure and the positive-control
init. A cpio content filter found no supervisor, RNDIS, `u_ether`, or D004
trigger files.

## Offline validation

- M1.3B and positive-control shell syntax: PASS.
- `setsid` invocation: PASS.
- Background child survives parent continuation: PASS.
- D001 bind precedes rescue-session dependency: PASS.
- Worker failure leaves mocked D001 state untouched: PASS.
- M1.3B critical D001 operations retained: PASS.
- Positive control excludes supervisor/RNDIS paths: PASS.
- newc, gzip, boot header, kernel payload, and SHA256SUMS: PASS.

No live test was performed.
