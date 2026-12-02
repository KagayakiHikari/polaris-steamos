# M1.7C-N2A-R4C-PC3A-R3 — live result

Date: 2026-09-23

## Classification

**M1.7C-N2A-R4C-PC3A-R3 INCONCLUSIVE — OBSERVER V3 WINDOW ENDED BEFORE TRIGGER; DEVICE-SIDE TRANSITION AND D001 RECOVERY PASS**

## What was executed

- Exactly one RAM-only `fastboot boot`.
- Exactly one `/sbin/m1.7c-request-d004-acm-test` trigger.
- Initial D001 rescue and COM3 shell validation.
- Observer V3 started with FAST_A, FAST_B, and Enricher.
- Read-only D001 removal poll, post-recovery rescue validation, supervisor-log read,
  and 30-second stability check.

## Results

Initial D001 passed:

- `VID_18D1:PID_D001`, COM3.
- `RESCUE_ALIVE`.
- Kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`.
- State `D001_READY`.
- `TRANSITION_ACCEPTED` and trigger exit success.

The host-side poll observed D001 removal. The device-side supervisor log showed:

```text
D001_UNBINDING
D004_BINDING
D004_ACM_ACTIVE function=acm.usb0 config=c.1 reused=yes
D004_HOLD
D004_UNBINDING
D001_RESTORING
D001_RECOVERED
STATE_RETURN D001_READY
TRANSITION_COMPLETE d001_ready=yes
```

D001/COM3 returned. Recovery `RESCUE_ALIVE`, kernel, `D001_READY`, and 30-second
stability passed.

## Why host D004 is not classified

Observer V3 was started at approximately `01:37:37` with a 180-second duration
and stopped at approximately `01:40:37`. The single transition trigger was sent
at `01:44:55`, after the observer had already stopped. Therefore the absence of
D004 records is **NOT evidence that Windows failed to enumerate D004**.

The Enricher also logged queue-sharing errors during the run. FAST_A and FAST_B
health continued, but the Enricher output is not a clean live observation gate.

## Safety

```yaml
fastboot boot: 1
transition trigger: 1
flash: 0
erase: 0
format: 0
reboot: 0
EDL: 0
UFS read: 0
UFS mount RO: 0
UFS mount RW: 0
UFS write: 0
persistent write: 0
Windows driver changes: 0
Windows network changes: 0
RNDIS test: 0
NCM test: 0
watchdog test: 0
manual ConfigFS repair: 0
manual UDC repair: 0
```

