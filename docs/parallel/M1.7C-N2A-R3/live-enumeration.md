# M1.7C-N2A-R3 live enumeration

Date: 2026-09-22. One RAM-only boot was authorized and performed. No
persistent device operation or Windows driver/network change was performed.

## Boot and D001

The N1R2 candidate matched 14,471,168 bytes and SHA-256
`63ca42c578d77625eb6441fdedf9ea44a462451354ed3eb0c14758cbd8232aaa`.
Fastboot accepted one boot (`Sending OKAY`, `Booting OKAY`, exit `0`, host
duration `416 ms`). D001 appeared as COM11; `RESCUE_ALIVE`, the exact kernel
release `7.1.0-rc1-sdm845-g85f1df2a4ec7`, and the RNDIS helper were confirmed.

## D004

The helper was sent exactly once. D004 enumerated as a healthy composite parent
with `usbccgp`/`usb.inf` and two children:

| Function | ID | Result |
|---|---|---|
| ACM | `USB\VID_18D1&PID_D004&MI_00` | COM12, `usbser`, healthy |
| RNDIS | `USB\VID_18D1&PID_D004&MI_02` | ProblemCode 28, no driver/service |

The RNDIS compatible IDs were `USB\Class_02&SubClass_06&Prot_00`,
`USB\Class_02&SubClass_06`, and `USB\Class_02`. No network adapter appeared.

## Fallback

D004 remained present after the 45-second window and an additional wait. D001
did not return. COM12 did not respond to a read-only log request while the
helper remained foreground, so device-side log fields are **UNKNOWN**, not
inferred.

Classification:

```text
M1.7C-N2A-R3 SAFETY STOP — D001 AUTOMATIC FALLBACK FAILED
```

Evidence: [raw host timeline](C:\polaris-project\artifacts\M1.7C-N2A-R3\windows-pnp-rndis-timeline.log).
