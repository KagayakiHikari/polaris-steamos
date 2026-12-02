# M1.7C-N1 — offline candidate review

Date: 2026-09-22. Host/offline preparation only; candidate has not been booted.

## Frozen inputs and candidate

- Kernel source HEAD: `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`; source tree remains clean.
- Kernel release: `7.1.0-rc1-sdm845-g85f1df2a4ec7`.
- Frozen `.config` SHA-256: `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`.
- Frozen `Image.gz-dtb`: `48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408`.
- Original M1.3B rescue and D001 remain unchanged. The earlier, superseded N1 r1 candidate is retained under `artifacts/M1.7C-N1/superseded-r1/` and excluded from the current SHA256SUMS.
- ConfigFS review corrected the candidate to rely on kernel-created `strings/`, `configs/`, and `functions/` parent groups, creating only the instances below them.

## Current artifact identity

| Artifact | Size | SHA-256 |
| --- | ---: | --- |
| `initramfs-m1.7c-n1.cpio` | 5,121,024 bytes | `1d8756e883cf11b8a9c62dd5f6ad4f79820a72cf6c4f7281f79fd33f6047a4f3` |
| `initramfs-m1.7c-n1.cpio.gz` | 2,207,521 bytes | `50c0867544b15b54f4c6af326b8d63ed7db99a811518208fcf23d343e9251a92` |
| `boot-m1.7c-n1-acm-ncm.img` | 14,311,424 bytes | `0a7edbfef01e98e0fc56c47bb7c4323c589a2117d956df1f4812e101fe839ea2` |

Boot header v1/page 4096 and frozen load addresses/cmdline match M1.3B. Extracted kernel bytes equal the frozen `Image.gz-dtb` hash above; extracted ramdisk equals the current candidate gzip exactly. The raw and compressed initramfs remain well below the 16 MiB investigation threshold and far below the prior 47 MiB-class boundary. The current artifact root `SHA256SUMS` has 22 entries, all independently rechecked; superseded-r1 is intentionally excluded.

## Static gates

- Exact-release modules: `libcomposite.ko`, `u_serial.ko`, `usb_f_acm.ko`, `u_ether.ko`, `usb_f_ncm.ko`; AArch64 and exact vermagic/dependency evidence is in `kernel-usb-network-module-audit.md`. No config, Image, DTB, or source patch was made.
- Gadget: D001 remains proven ACM-only identity; D002 is experimental ACM+NCM. Both functions are linked before the single UDC bind. No DHCP or default route; phone address is `192.168.7.2/24`. ACM fallback is attempted on NCM module/config failure; USB0 failure leaves ttyGS0 rescue.
- Handoff: manual request only; NFSv4.1/TCP/2049 mounted `ro,nosuid,nodev`; validates shell, dynamic linker and directories; moves `/dev`, `/proc`, `/sys`, `/run`; PID 1 invokes `switch_root -c /dev/ttyGS0 /newroot /bin/sh -i`. It does not start systemd. Pre-commit failures restore mounts best-effort, unmount the NFS root and return to rescue. The post-switch_root exec boundary is inherently not rollback-safe and is documented.
- Shell/Python syntax checks pass; all six PowerShell scripts parse. Static verifier checks ConfigFS group usage, state order, one bind call site, ACM fallback, static IP/no route, manual-only handoff, read-only NFS options, mount-move order and ttyGS0 shell target.
- The existing Arch extraction was checked against the frozen tarball, bash/linker hashes and required paths. `prepare-arch-nfs-root.sh --check` passes and makes no directory or mount changes. No duplicate extraction was made.

## Host readiness boundary

- WSL2 is NAT-based; the prepared design listens only on `192.168.7.1:2049` and forwards to the dynamically resolved Ubuntu-24.04 WSL IPv4:2049. Microsoft's WSL guidance describes the separate WSL2 address and `portproxy` approach; no rule was applied.
- WSL kernel NFSD support exists, but `rpc.nfsd`, `exportfs`, and `mount.nfs` are absent. NFS server activation requires user-approved installation of `nfs-kernel-server`; this was not installed.
- Windows NCM is not established on this PC. Build 19045 has `UsbNcm.inf` but no `System32\drivers\UsbNcm.sys`; current Microsoft references differ in scope on Windows 10 host support. The D002 adapter must be observed before configuring its address.
- Export remains a proposal only: dedicated pseudo-root with `fsid=0`, read-only Arch child, exact observed WSL-side client `/32`, and `no_root_squash` only to preserve the read-only rootfs ownership view. Keep default `secure` unless a live capture proves the proxied client source port is >=1024; add `insecure` only then and only for that observed `/32`.

## Disposition

Offline candidate and script package are ready for review. The host NCM/NFS transport is not ready for a live test. No script was applied, no package was installed, no device was accessed, and the NFS root was not mounted/exported.

Classification: **M1.7C-N1 BLOCKED — HOST NFS / NETWORK PATH NOT READY**.
