# M1.7C-N1R3A3-PC1 — Pure D001 + idle detached supervisor

Date: 2026-09-22
Scope: offline construction and validation only

## Result

Classification: **M1.7C-N1R3A3-PC1 COMPLETE — PURE D001 + IDLE DETACHED SUPERVISOR CANDIDATE READY**

The PC1 candidate was built from the verified PC0 artifact lineage at `artifacts/M1.7C-N1R3A2-PC/`. No device access or live test was performed.

## Exact PC0 → PC1 diff

The final `init` diff contains only this detached launch block after the unchanged PC0 ACM rescue worker launch:

```sh
# PC1-only addition. This process never touches USB, ConfigFS, or ttyGS0.
/bin/sh /sbin/m1.7c-idle-supervisor </dev/null >> /run/m1.7c-idle-supervisor.log 2>&1 &
idle_supervisor_pid=$!
pc_trace "IDLE_SUPERVISOR_START_RETURNED PID=$idle_supervisor_pid"
```

`diff -u` reports no other change. D001 ConfigFS setup, UDC binding, ACM setup, `setsid /bin/sh /init --usb-session`, ttyGS0 rescue, `RESCUE_ALIVE`, and PID1 rescue behavior remain PC0-identical.

## Supervisor contract

- Path: `/sbin/m1.7c-idle-supervisor`
- stdin: `/dev/null`
- stdout/stderr: `/run/m1.7c-idle-supervisor.log`
- State: `/run/m1.7c-idle-supervisor.state`
- PID: `/run/m1.7c-idle-supervisor.pid`
- Behavior: detached startup, PID record, `IDLE` state, two-second heartbeat, signal cleanup.
- USB/ConfigFS/UDC/ttyGS0/RNDIS/NCM access: none by implementation and static filter.
- Supervisor failure is non-critical; PID1 proceeds to the unchanged rescue path.

## Offline validation

All executed checks passed:

1. Supervisor shell syntax.
2. PC1 init shell syntax.
3. Long-running supervisor does not block init continuation.
4. Startup failure does not prevent rescue reachability.
5. Unexpected supervisor exit does not affect rescue reachability.
6. Heartbeat and state behavior.
7. No ConfigFS/USB access in supervisor.
8. No ttyGS0/USB-function access in supervisor.
9. PC0 critical D001 path unchanged.
10. PC1 addition is detached idle launch only.
11. PC0 rescue-session path remains present.
12. newc cpio, gzip integrity, Android boot header, kernel payload, and SHA256SUMS checks.

The kernel payload matches the frozen `Image.gz-dtb` hash `48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408`. The frozen kernel config hash is `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`. Source commit is `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`.

## Candidate

| Item | Size | SHA-256 |
|---|---:|---|
| `boot-m1.7c-pc1-idle-supervisor.img` | 13,918,208 | `9a333ad6874e8f86d0fbf7ab59e135c6f150e838154295f0da573f801403c19b` |
| raw initramfs cpio | 3,994,624 | `2398c5f3f23ea36f65817de8ae5fd7d35779853616bb129d714cbffc6999cd3e` |
| gzip initramfs | 1,811,244 | `d20141a9358ff79bbccc35b17bd8efc77895626e7c60ccb75efe0aa07ca3e7f0` |
| `init` | 5,440 | `c05b4921dcf5fabc9e43da7da539d7190215587e441ded7971f59f4eb73dfac1` |
| `m1.7c-idle-supervisor` | 752 | `3e10a9dcf7ab2c75c4790d0f114df83534a7e610ce49cfb0dedbc52835d0a569` |

Boot header review: `ANDROID!`, header version 1, page size 4096, kernel size 12,098,320, ramdisk size 1,811,247, ramdisk offset `0x01000000`, cmdline unchanged as `rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0`.

## Device and safety

No Fastboot command, RAM boot, COM access, UFS read/mount/write, partition operation, Windows driver/network change, or persistent device write was performed.

The candidate is ready for a separately authorized PC1 live test only.
