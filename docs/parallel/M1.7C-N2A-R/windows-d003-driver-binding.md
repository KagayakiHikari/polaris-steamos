# M1.7C-N2A-R — Windows D003 driver binding

Live observation: 2026-09-22. No driver or network state was modified.

Parent:

- Instance: `USB\VID_18D1&PID_D003\REDACTED-INSTANCE`
- Friendly name: `USB Composite Device`
- Class GUID: `{00000000-0000-4000-8000-000000000031}`
- Compatible IDs include `USB\COMPOSITE`
- Service: `usbccgp`
- INF: `usb.inf`
- Provider: Microsoft; version `10.0.19041.6456`; status OK
- Children: MI_00 and MI_02

ACM child:

- `USB\VID_18D1&PID_D003&MI_00...`
- COM10, `usbser`, `usbser.inf`, Microsoft `10.0.19041.3636`, status OK
- Compatible IDs: `USB\Class_02&SubClass_02&Prot_01`, `USB\Class_02&SubClass_02`, `USB\Class_02`

NCM child:

- `USB\VID_18D1&PID_D003&MI_02...`
- Friendly name `CDC NCM`
- Compatible IDs: `USB\Class_02&SubClass_0d&Prot_00`, `USB\Class_02&SubClass_0d`, `USB\Class_02`
- Status: `CM_PROB_FAILED_INSTALL`
- Service, INF, driver, provider and version: unavailable

This confirms the parent composite split and ACM binding. It also confirms a host-side NCM child driver-install failure for this Windows host. It does not establish that all Windows versions lack NCM support.
