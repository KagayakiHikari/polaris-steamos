# M1.7C-N1R — D002 PnP binding analysis

Date: 2026-09-22. Source: `artifacts/M1.7C-N2A/windows-pnp-after.txt`.

Observed after the one N2A RAM-only boot:

- `USB\VID_18D1&PID_D002` parent was present.
- Friendly name: `Android ADB Interface`.
- PnP class: `AndroidUsbDeviceClass`; status and problem code were healthy.
- Service: `WinUSB`; provider: Xiaomi Technology, Inc.; version `16.0.0.0`; INF `oem8.inf`.
- No D002 Ports/ACM child and no NCM/Remote-NDIS adapter appeared.

This proves parent-level binding to the OEM Android/WinUSB device, not successful composite child enumeration. Device-side logs and USB descriptors were unavailable because the debug channel disappeared. The corrected finding is `D002 COMPOSITE CHILD ENUMERATION FAILED`; Windows NCM host support remains unresolved.
