# M1.7C-N1 — later live-test plan (not executed)

This is a future N2 checklist, not authorization to run it now.

1. Resolve the Windows 10 NCM driver discrepancy first. The current Windows 10 build is 19045; UsbNcm.sys was not found at the standard System32 driver path. Do not assume D002 produces a network adapter.
2. Separately approve and install the required WSL NFS server userland package nfs-kernel-server; validate WSL kernel NFSDv4 and an NFSv4-only export. No package has been installed.
3. Review dry-run scripts and exact rollback ownership markers. Require an explicit adapter alias and inspect all existing endpoint/firewall conflicts.
4. Set host NCM address and narrow firewall, prepare read-only Arch bind/export, then set the TCP/2049 portproxy to the current WSL NAT IPv4. Confirm the server is reachable on the isolated NCM path before device boot where possible.
5. Re-check candidate hash and exact-release module manifest. Keep M1.3B D001 as the proven fallback; never overwrite it.
6. Only after host setup is ready, obtain separate authorization for exactly one RAM-only boot of D002. Do not flash, erase, format, reboot, EDL, or mount UFS.
7. First verify D002 ACM and NCM enumeration, host adapter alias, static addresses, and TCP/2049 reachability. Keep rescue shell responsive. Do not request NFS handoff until those gates pass.
8. If manually testing handoff, invoke exec /sbin/m1.7c-nfs-handoff. Confirm read-only NFSv4.1, /bin/sh, linker, /usr/lib, moved /dev /proc /sys /run, ConfigFS and ttyGS0, then stop at the interactive /bin/sh. Do not start systemd.
9. Capture the WSL-side source address/port before finalizing exports. Use a /32; use insecure only if a non-reserved source port is observed.

N1 itself performs no live test, no host script, no package install, and no device operation.
