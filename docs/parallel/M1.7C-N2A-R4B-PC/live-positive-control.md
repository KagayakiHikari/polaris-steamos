# M1.7C-N2A-R4B-PC live positive-control result

Date: 2026-09-22

## Candidate and boot

```text
Candidate: artifacts/M1.7C-N1R3A2-PC/boot-m1.7c-n1r3a2-d001-positive-control.img
Size: 13,918,208 bytes
SHA-256: c0aa43bc4069312c99cc58e76d02257e478c37f51e85b17a92f2b95a54a2dce3
Fastboot device: [serial-redacted]
Product: polaris
Unlocked: yes
Sending: OKAY
Booting: OKAY
Exit code: 0
Host duration: 0.407 s
RAM-only boot count: 1
```

## USB timeline

The Fastboot command wrapper did not record an absolute T0 timestamp. The
read-only observer began at `2026-09-22T21:32:57.1216587+08:00`; the first
snapshot at `2026-09-22T21:32:57.1782751+08:00` already contained D001/COM3.
Fastboot disappearance was not independently timestamped. D001/COM3 remained
present in every subsequent snapshot through the 75-second observer ending at
`2026-09-22T21:34:14.0750143+08:00`.

```text
T0 fastboot boot: absolute timestamp NOT CAPTURED; command accepted
T1 fastboot disappearance: NOT CAPTURED
T2 D001: present in first observer snapshot
T3 COM3: present in first observer snapshot
```

## Rescue validation

- VID_18D1:PID_D001: PASS.
- COM3: PASS; PnP status OK; `usbser`.
- Prompt `/ #`: PASS.
- `RESCUE_ALIVE`: PASS.
- `uname -r`: `7.1.0-rc1-sdm845-g85f1df2a4ec7`.
- `echo M1_7C_POSITIVE_CONTROL_OK`: PASS.
- 30.18-second host-side serial stability wait: PASS.
- `echo M1_7C_POSITIVE_CONTROL_STABLE`: PASS.
- Stable kernel: PASS.
- `ps`: command unavailable in the minimal rootfs; no supervisor was expected
  in this pure positive-control.

The RAM trace showed D001 bind and ttyGS0 readiness before the USB session
spawn. Device timestamps were `1970-01-01` because the rescue environment had
no usable wall clock; host timestamps are authoritative for the USB timeline.

## Scope and safety

No supervisor, watchdog, RNDIS, D004 trigger, UFS, NFS, Windows driver change,
Windows network change, or persistent write was performed.

Classification: **M1.7C-N2A-R4B-PC COMPLETE — M1.3B-LINEAGE D001 POSITIVE CONTROL PASS**
