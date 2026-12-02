# M1.7C-N1 — frozen BusyBox and mount handoff audit

Audit date: 2026-09-22.

Frozen BusyBox: BusyBox 1.36.1 static AArch64, 2,171,544 bytes, SHA-256 8adb4a60418e70695e45ab6410e88cc39e2a75d625f66994593acf92db5cbaf2. The executable in the M1.3B root tree and the source-tree build output have identical hashes. The frozen .config hash is 778dd8bc28c01f77590b07b25cb6665faab871041ec55bbeba3e4c69a2160fbc.

Required applets are enabled in that exact config: ip, ifconfig, route, mount, switch_root, insmod, modprobe, mkdir, cat, grep, sh/ash, sleep, mv, rm, rmdir, kill, umount, setsid, cttyhack, stty, readlink, uname, dmesg, tail, and ls. The candidate uses explicit insmod paths; it does not depend on modprobe metadata.

NFS mount support: the optional BusyBox FEATURE_MOUNT_NFS helper is not configured. This does not by itself disable NFS mounts on this frozen kernel: BusyBox 1.36.1's non-FEATURE_MOUNT_NFS path explicitly resolves the server address, adds addr=, and passes the textual options to mount(2), documenting support on Linux 2.6.23 and later. The frozen kernel is 7.1.0-rc1 and has CONFIG_NFS_FS=y, CONFIG_NFS_V4=y, CONFIG_NFS_V4_2=y, CONFIG_INET=y, and CONFIG_ROOT_NFS=y. Therefore the NFSv4 mount path is source/config-confirmed, but is not runtime-tested in this offline phase.

Move and console behavior: CONFIG_FEATURE_MOUNT_FLAGS=y; mount.c maps --move to MS_MOVE. CONFIG_SWITCH_ROOT=y. The exact BusyBox switch_root source requires PID 1 and provides -c to reopen standard I/O on the new root's console. Accordingly, the user-facing handoff helper only posts a request; the PID 1 loop performs the actual mount moves and switch_root. The helper must be invoked as exec /sbin/m1.7c-nfs-handoff from the ACM shell so that the requesting shell session can be retired cleanly.

The read-only NFS mount intentionally omits noexec because the first-stage target must execute the AArch64 /bin/sh. It uses ro,nosuid,nodev and NFSv4.1/TCP/2049. systemd is detected and logged but never executed.
