# M1.7C-N1R3A3-PC3A — supervised ACM-only PID transition

Date: 2026-09-23

## Scope

Offline-only construction from the live-validated PC2 candidate. No Fastboot,
device, COM, UFS, or Windows operation was performed.

## ConfigFS audit

The PC2 init creates `/sys/kernel/config/usb_gadget/mix2s_m1`, selects the
actual primary UDC (`a600000.usb` on the proven live sessions), writes vendor
`0x18d1` and product `0xd001`, creates `functions/acm.usb0`, links it into
`configs/c.1`, and binds the selected UDC. PC3A copies that init byte-for-byte.

The offline transition design is therefore:

1. Read and retain the current UDC, vendor, and product values.
2. Unbind the UDC.
3. Write only `idProduct=0xd004`.
4. Rebind the same retained UDC, reusing `acm.usb0` and `c.1`.
5. Hold the D004 ACM-only state for 10 seconds.
6. Unbind, write `idProduct=0xd001`, and rebind the same UDC.

This is **design-feasible from the audited ConfigFS layout**. Whether the
frozen kernel/Qualcomm UDC accepts the live PID-only sequence is **not proven**
until the separately authorized PC3A live test.

## PC2 → PC3A changes

- PC2 init is byte-identical in PC3A.
- The existing D001 setup, ACM function/configuration, UDC bind, setsid rescue
  session, ttyGS0 handling, RESCUE_ALIVE path, and PID1 fallback are unchanged.
- The detached state supervisor becomes the sole owner of one ACM-only
  transition. It records `TRANSITION_REQUESTED`, a 2-second grace interval,
  the D001/D004 phases, and D001 recovery.
- `/sbin/m1.7c-request-d004-acm-test` only creates a request and immediately
  returns `TRANSITION_ACCEPTED`; it does not access ConfigFS or the UDC.
- Existing PC2 normal/failure requests remain state-only.
- Failure recovery distinguishes `TRANSITION_FAILED` and
  `D001_RESTORE_FAILED`; the latter never reports `D001_READY`.
- No second supervisor, watchdog, additional USB function, or host-side
  transition actor was added.

## Offline validation

The final run passed 33 gates. It exercised the normal transition, D004 bind
failure, PID write failure, D004 unbind failure, D001 restore-bind failure,
duplicate request protection, request-client disconnect isolation, PC2 normal
and failure requests, heartbeat continuity, shell syntax, newc, gzip, Android
header, frozen kernel payload, ramdisk round-trip, and SHA256SUMS.

The mock sequence passed:

```text
D001_READY → TRANSITION_REQUESTED → D001_UNBINDING → D004_BINDING
→ D004_ACM_ACTIVE → D004_HOLD → D004_UNBINDING → D001_RESTORING
→ D001_RECOVERED → D001_READY
```

## Candidate

- Image: `artifacts/M1.7C-N1R3A3-PC3A/boot-m1.7c-pc3a-d004-acm-transition.img`
- Size: `13,918,208` bytes
- SHA-256: `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`
- Raw cpio: `4,002,816` bytes; SHA-256
  `0c7206a152de48dc5daf4525ac86dde7d6c1a3351ecf8b6b10052eb41874e1e9`
- Compressed initramfs: `1,812,861` bytes; SHA-256
  `09faeb4982d3fc7c8c4e8d369bfd68a17f9c3ddd8f1c8220c2dc97cc08499051`
- Frozen Image.gz-dtb SHA-256:
  `48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408`
- Frozen config SHA-256:
  `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`

## Safety

```yaml
fastboot boot: 0
device access: 0
COM access: 0
flash: 0
erase: 0
format: 0
reboot: 0
EDL: 0
UFS access: 0
UFS write: 0
persistent write: 0
Windows driver changes: 0
Windows network changes: 0
```

Classification: **M1.7C-N1R3A3-PC3A COMPLETE — SUPERVISED D001 → D004 ACM-ONLY → D001 CANDIDATE READY**.
