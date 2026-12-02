# M1.7C-N2A-R4C-PC3A — live transition result

Date: 2026-09-23

## Classification

**M1.7C-N2A-R4C-PC3A INCONCLUSIVE — DEVICE TRANSITION LOG COMPLETED, D004 HOST ENUMERATION NOT OBSERVED**

The candidate was booted exactly once. The device-side supervisor log records
the complete requested sequence and final D001 recovery. However, the Windows
PnP observer recorded only the initial and final D001 COM3 device; it recorded
neither a D001 disappearance nor a D004 parent/ACM child. Therefore D004 host
enumeration and a real D001 → D004 → D001 USB timeline are not proven.

## Boot

- Candidate: `artifacts/M1.7C-N1R3A3-PC3A/boot-m1.7c-pc3a-d004-acm-transition.img`
- Size: `13,918,208` bytes
- SHA-256: `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`
- Fastboot product: `polaris`
- Fastboot unlocked: `yes`
- Sending: `OKAY`
- Booting: `OKAY`
- Exit code: `0`
- Duration: `412 ms` measured host-side; fastboot reported `0.389 s`
- RAM-only boot count: `1`

## Initial D001

- Host identity: `USB\\VID_18D1&PID_D001\\REDACTED-INSTANCE`
- COM: `COM3`
- PnP status: `OK`
- ProblemCode: `CM_PROB_NONE`
- `RESCUE_ALIVE`: captured
- Interactive prompt: captured
- Kernel: `7.1.0-rc1-sdm845-g85f1df2a4ec7`
- State: `D001_READY`
- Supervisor PID: `168`
- Heartbeat: advancing

## Transition request

- Intended command: `/sbin/m1.7c-request-d004-acm-test`
- Trigger count: `1`
- `TRANSITION_ACCEPTED`: captured
- Helper exit code: `NOT CAPTURED`
- Input note: the first serial write omitted the newline; the original input
  was completed once. The shell reported `sh: n: not found`, then the helper
  returned `TRANSITION_ACCEPTED`. No second helper command was sent.

## Device-side transition evidence

Observed in `/run/m1.7c-state-supervisor.log`:

```text
D004_REQUEST_ACCEPTED id=865 type=acm-only
TRANSITION_ORIGINAL_UDC a600000.usb original_product=0xd001 original_vendor=0x18d1
TRANSITION_REQUESTED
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

The requested `/run/m1.7c-transition.log` did not exist; this implementation
records transition evidence in `/run/m1.7c-state-supervisor.log`.

## Windows USB timeline

The independent PnP observer captured:

```text
2026-09-23T00:22:21.7040076+08:00
COM3 / USB\\VID_18D1&PID_D001\\REDACTED-INSTANCE / OK / CM_PROB_NONE
```

No `VID_18D1&PID_D004` parent or D004 ACM COM child was captured. The final
read-only snapshot again showed D001 on COM3 with `OK` / `CM_PROB_NONE`.

## Recovery and stability

- D001 recovery shell: PASS
- COM: COM3
- `PC3A_D001_RECOVERY_OK`: PASS
- Kernel after recovery: correct
- Final state: `D001_READY`
- Heartbeat after recovery: advancing
- Post-recovery observation: `32.7` seconds
- `PC3A_STABILITY_OK`: PASS
- D001 lost during post-recovery window: `NO`

## Interpretation

Observed: supervisor-side unbind/PID-write/rebind sequence completed and D001
rescue remained usable after recovery.

Not proven: D004 was visible to Windows, D004 ACM received a healthy COM
interface, or the host observed the expected USB disappearance/reappearance
timeline.

Core isolation answer: **UNKNOWN**.

No retry, manual repair, second trigger, or PC3B operation was performed.
