# M1.7C-N1R — failed N1 candidate audit

Audited `artifacts/M1.7C-N1/init` without touching the device.

The default path selected `mode=ncm`, `pid=d002`, loaded NCM dependencies, created ACM+NCM links, and only then attempted the first UDC bind. The ACM-only D001 path was a fallback after NCM module/configuration failure. Consequently a parent-level D002 enumeration with no ACM child could leave the experiment without its own debug channel.

The file did create ConfigFS parent groups, linked both functions before bind, and checked the bind return value. Those static properties do not prove runtime descriptor success. N2A supplied no device-side log to distinguish UDC, descriptor, or Windows child binding failure.
