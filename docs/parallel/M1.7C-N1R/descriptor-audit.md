# M1.7C-N1R — descriptor audit boundary

Static candidate facts:

- Proven default: `idVendor=0x18d1`, `idProduct=0xd001`, `bcdUSB=0x0200`, ACM class `0x02`.
- Manual diagnostic only: PID `0xd003`, `bDeviceClass=0xef`, subclass `0x02`, protocol `0x01`, ACM and NCM links both present before bind.
- Deterministic NCM MACs: `02:00:00:00:00:03` and `02:00:00:00:00:04`.

No physical USB descriptor capture is claimed. Runtime interface count and Windows compatible IDs must be collected only in a separately authorized live retest.
