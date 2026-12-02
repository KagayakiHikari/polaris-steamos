# M1.7C-N1R2 automatic fallback review

The helper has one manual D004 ACM+RNDIS attempt and a 45-second observation
window. On normal exit, timeout, signal, or setup failure, its exit trap makes
one cleanup attempt and reconstructs D001 ACM-only on the same selected UDC.

The fallback is a runtime configfs operation in RAM, not a persistent device
write. It does not touch UFS, partitions, Fastboot, or the boot partition.

The D001 default in `/init` is independent of the helper, so a helper failure
does not remove the proven first-rescue path from the candidate image.
