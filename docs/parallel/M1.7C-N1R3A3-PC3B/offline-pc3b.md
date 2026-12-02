# M1.7C-N1R3A3-PC3B — offline ACM+RNDIS candidate

Date: 2026-09-24  
Scope: host/offline build and validation only. No live boot or device operation.

## Frozen inputs and historical recipe

- PC3A input: `artifacts/M1.7C-N1R3A3-PC3A/boot-m1.7c-pc3a-d004-acm-transition.img`, 13,918,208 bytes, SHA-256 `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`.
- Observer V3.2: `artifacts/pc3a-observer-v3.2.ps1`, SHA-256 `7bf0c49c2890355fdd0a9e8603371fe7e00b461f025d88c88cf4bdc5998b4741`.
- Frozen kernel/config: kernel release `7.1.0-rc1-sdm845-g85f1df2a4ec7`; `Image.gz-dtb` SHA-256 `48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408`; config SHA-256 `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`.
- Historical implementation reused: `artifacts/M1.7C-N1R2/m1.7c-test-rndis` plus its exact-release `u_ether.ko` and `usb_f_rndis.ko`. Reused parts are module order, `rndis.usb0`, diagnostic MAC values, composite class tuple, and ACM-first/RNDIS-second link order. The historical recipe built a separate gadget; PC3B instead mutates the already proven PC3A gadget while unbound, retains its ACM function/configuration, and delegates ownership to the existing supervisor. Historical Windows MI_02 observation is prior evidence only, not a PC3B live result.

## PC3A delta and topology

The initial `/init` is byte-identical to PC3A. D001 identity, ACM ConfigFS setup, ACM link, selected UDC/bind, `setsid` rescue shell, `ttyGS0`, `RESCUE_ALIVE`, and PID1 behavior were not edited. The PC1 idle supervisor and existing ACM-only request helper are byte-identical and retain their previous meanings.

The only functional change is the new separate `/sbin/m1.7c-request-d004-rndis-test` request path and the corresponding D004 stage in the existing state supervisor. At initial D001, the RNDIS modules are not loaded and no RNDIS ConfigFS function/link is present.

| Phase | VID:PID | Configuration |
|---|---|---|
| Initial/recovered | `18D1:D001` | Existing `c.1` with `acm.usb0` only; D001 class remains `0x02` |
| Transition | `18D1:D004` | Same gadget/UDC/config; `acm.usb0` linked first, `rndis.usb0` second; class tuple `0xef/0x02/0x01` |
| RNDIS parameters | D004 only | device `02:00:00:00:00:03`; host `02:00:00:00:00:04` |

The candidate contains no IP setup, DHCP, route, `ip link up`, driver operation, or network test. Link creation order is recorded and follows the historical recipe, but Windows interface numbering remains a live-observation item; PC3B has not established a new MI number.

## Module inventory

| Module | Size | SHA-256 | vermagic / dependency |
|---|---:|---|---|
| `libcomposite.ko` | 1,141,584 | `498ed862a8bef5974b3867ed33bea932bca36579115aafacb695308f5cc8b9cf` | frozen PC3A |
| `u_serial.ko` | 359,984 | `f0a45259e0f9805804c6bdae5b9c34166bd331262f3adc8dd4cb9c060bd6c37f` | frozen PC3A; `libcomposite` |
| `usb_f_acm.ko` | 308,040 | `2aa77e1373be623e58a3c194a4abc8a62d8383421e0c23449df73625417756da` | frozen PC3A; `libcomposite,u_serial` |
| `u_ether.ko` | 661,840 | `b28ffbd6ddb427651cc5180ab776cabfd39aa7918e51b9709657a10f4c13c523` | exact release; AArch64; `libcomposite` |
| `usb_f_rndis.ko` | 1,019,912 | `4cfd81dfa4a4c88b4b3376c4f7d9d8ceeab4a8b43c1badf3e08037de7757e3a7` | exact release; AArch64; `libcomposite,u_ether` |

RNDIS load order is `u_ether.ko` then `usb_f_rndis.ko`, after D001 UDC unbind. The observed `modinfo` vermagic for both added modules is `7.1.0-rc1-sdm845-g85f1df2a4ec7 SMP preempt mod_unload aarch64`. The PC3A ACM module closure remains present and hash-identical.

## State and failure handling

Normal path: `D001_READY → TRANSITION_REQUESTED → D001_UNBINDING → D004_PREPARING → RNDIS_LINKED → D004_BINDING → D004_COMPOSITE_ACTIVE → D004_HOLD (10 s) → D004_UNBINDING → D001_RESTORING → D001_RECOVERED → D001_READY`.

The new helper uses a distinct lock/request/result path, returns `TRANSITION_ACCEPTED` immediately, and does not touch ConfigFS. The supervisor remains the sole transition owner. The legacy ACM-only trigger remains separate.

Offline ConfigFS mock results:

- `u_ether` load failure and `usb_f_rndis` load failure: D001 restored; request failed.
- RNDIS function creation failure and RNDIS link failure: D001 restored; request failed.
- D004 PID/bind failure: RNDIS link/function cleaned; D001 restored; request failed.
- First D004 unbind failure: one recovery-unbind attempt succeeded; D001 restored and request completed, with the recovery attempt logged.
- D001 restore-bind failure: state remained `D001_RESTORE_FAILED`; no `D001_READY` claim.
- Normal mock snapshot: D001 ACM-only → D004 ACM+RNDIS with both MACs → recovered D001 ACM-only, with no RNDIS link/function remaining.

These are offline fake-ConfigFS tests, not kernel ConfigFS runtime evidence.

## Candidate and artifact review

- Candidate: `artifacts/M1.7C-N1R3A3-PC3B/boot-m1.7c-pc3b-d004-acm-rndis.img`.
- Size: 14,475,264 bytes; SHA-256 `3a5d3a20112dba73d0009cc82ec82a8376639ea7108208533f2c10bd6089a08a`.
- Raw newc cpio: 5,694,464 bytes; SHA-256 `ca59920e527f2a1242c11abec8a781a21ea6f53f3d7fb6765953f6cdd35719f1`.
- Gzip ramdisk: 2,370,338 bytes; SHA-256 `84bfdea3338a655e21a5f2367c0702612b01a70fa48da50a617b20be21a251c4`.
- Header: Android boot header v1, page size 4096, ramdisk load address `0x01000000`, cmdline `rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0`.
- Extracted kernel payload size 12,098,320 bytes and SHA-256 match the frozen `Image.gz-dtb`; the boot payload's ramdisk round-trips byte-for-byte to the gzip artifact. The DTB remains inside the unchanged frozen kernel blob.
- Size safety limit: 67,092,480 bytes; margin: 52,617,216 bytes.
- `SHA256SUMS`: all entries verify. The image is for RAM-only testing and is labeled **NEVER FLASH THIS EXPERIMENTAL IMAGE**.

The offline suite reports 64 PASS checks, including frozen input hashes, module dependency/ELF checks, topology snapshots, trigger duplicate protection, failure recovery, shell syntax, newc/gzip, Android header, kernel and ramdisk extraction, image-size margin, no IP/network configuration, and checksum verification.

## Live boundary and next acceptance

No Fastboot, device, COM, UFS, transition trigger, Windows driver/network, flash/erase/format, reboot, EDL, or persistent-device operation was performed. Therefore **RNDIS live enumeration, Windows RNDIS binding, and a PC3B MI number remain unverified**. Historical `ProblemCode 28` is not a PC3B result; if the next live run observes an RNDIS child with that code, record it as interface enumeration present but driver binding unresolved. Do not install a driver or configure networking in that stage.

Next live acceptance outline (not executed): verify one Fastboot device and `polaris`/`unlocked=yes`; verify candidate size/hash; perform exactly one RAM-only boot; verify initial D001, COM, rescue shell, and kernel; start Observer V3.2 and require both fast channels ready before exactly one new RNDIS trigger; record D001 removal, D004 parent, ACM child/COM, RNDIS child's actual hardware ID/interface number and problem code, hold/removal, D001 return, rescue recovery, and stability. A present RNDIS child with ProblemCode 28 is acceptable for composite-enumeration scope; it is not a driver-binding pass. No driver/INF, IP, route, ping, firewall, NFS, watchdog, or second boot/trigger belongs in that test.

Recommended next task only: **M1.7C-N2A-R4C-PC3B-LIVE — ONE RAM BOOT + ONE D004 ACM+RNDIS TRANSITION WITH OBSERVER V3.2**. Execute: NO.

Never flash this experimental image.
