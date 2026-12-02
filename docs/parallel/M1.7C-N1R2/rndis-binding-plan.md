# M1.7C-N1R2 RNDIS binding plan

The device will first enumerate as the already proven D001 ACM-only rescue.
The helper then creates one composite configuration containing ACM and RNDIS.

Expected Windows parent binding is `usbccgp` for the composite device. The
ACM child should continue to use the inbox `usbser` path. The RNDIS child is
expected to require the Windows RNDIS template through a matching composite or
vendor INF; this is classified INF-assisted until a live descriptor test proves
otherwise.

No driver is installed, updated, removed, enabled, or disabled in N1R2.
The existing `oem*.inf` audit found no parent-level `VID_18D1&PID_D004`
match. A custom INF is deliberately not generated yet because the live RNDIS
interface number and hardware ID have not been observed.
