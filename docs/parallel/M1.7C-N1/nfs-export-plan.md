# M1.7C-N1 — read-only NFSv4 export plan

Verified source extraction is reused; no extraction or duplicate rootfs was made in this phase.

- Original verified Arch tree: /home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64
- Intended read-only bind target: /home/project-user/mix2s-steamos-build/nfs/archroot
- Dedicated NFSv4 pseudo-root: /home/project-user/mix2s-steamos-build/nfs
- Client mount path: 192.168.7.1:/archroot

The frozen source tarball SHA-256 is 42a4eeaa038994ffd31fa173256ef2f0ef511358eeb41b9ea1f8626391b9b319. The extraction baseline records 49,104 archive entries, preserved numeric ownership/modes, and 165 package descriptions. Critical baseline checks: /usr/bin/bash SHA-256 b78c3c42443dbf176e9b4b1018bfbba496e7d0fa63d962e7a6f144b6c88bfa2c; /lib/ld-linux-aarch64.so.1 SHA-256 b1f2738bdb51e6419d7062f96c8a44bd68853698dc5ac624fa6ca9f9b03d456d; /usr/lib/systemd/systemd exists. Source evidence is also recorded in docs/M1.6A_ROOTFS_BASELINE.md.

Export proposal (not applied): use the dedicated parent as fsid=0, read-only, sync, no_subtree_check, no_root_squash, and crossmnt only after ensuring that /home/project-user/mix2s-steamos-build/nfs contains no children/mounts except archroot. The Arch tree is separately mounted read-only at that one child. The client path is then /archroot. A dedicated empty parent limits crossmnt exposure to the one intended root.

Use the exact WSL-side peer IPv4 observed on the proxied connection as a /32 client restriction; do not guess that it remains 192.168.7.2. Keep ro. no_root_squash is proposed only because a rootfs with root-owned restrictive directories must be presented with its ownership semantics to the rescue client; with ro, the client receives no write capability, but root on the client can read the public rootfs. The host firewall and isolated USB link are additional boundaries, not substitutes for NFS authentication.

The exports secure default requires a client source port below 1024. Windows portproxy's second TCP leg may use an ephemeral source port; this is unverified. Add insecure only if a later capture proves it necessary, and only on the same observed /32. Do not export to wildcard or the full subnet merely to make the test pass.

The file artifacts/M1.7C-N1/host/prepare-arch-nfs-root.sh rechecks frozen tarball and critical files. It defaults to --check; --apply would create a read-only bind mount, but it was not run. No /etc/exports file was changed.
