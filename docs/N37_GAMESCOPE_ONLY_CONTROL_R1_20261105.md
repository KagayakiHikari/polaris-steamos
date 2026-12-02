# N37-GFX-ONLY-R1: gamescope-only USB stability control (2026-11-05)

## Question

不启动 Steam/FEX，同配置的 gamescope 图形负载是否仍会触发相同 USB 死亡签名？
(Does the same-config gamescope graphics load alone trigger the USB death signature?)

## Verdict

**USB_SURVIVED_GAMESCOPE_ONLY** — display/GPU path exonerated; the differentiator
is the Steam/FEX payload, not the graphics stack.

## Design (single variable)

Identical to the N36/N37 R12 path except the gamescope child:

| element | R12 (failing) | gfx-only control |
|---|---|---|
| gamescope flags | `--backend drm --force-orientation normal --expose-wayland --force-composition -w 1080 -h 2160 -W 1080 -H 2160 --nested-refresh 30` | identical |
| seatd/firmware/render-node grant/debugfs/guard | same | same |
| child after `--` | FEX → steam.sh (PV runtime, WebHelper) | native vkcube 540x1080 wayland fifo |
| client binary | x86_64 via FEX | ARM aarch64 (sha `671fc8e7…`, from n9a-runtime, staged to tmpfs `/run/n37/vkcube-rt`) |
| outer bound | 620s | 620s (vkcube inner bound 600s) |

Environment restore was the full R12-equivalent (4 NFS mounts, fuel module, FEX,
provider, steam-home staged) — only the launched payload differed.

## Timeline (this boot, boot_id 688a84b9-…)

- 02:12 fastboot boot (frozen image sha `127e2413…` verified)
- 02:12–02:14 D001 rescue → D004 transition (COM16 + RNDIS + composite)
- 02:13 NFSv4.1 root + switchroot + `N5B_SYSTEMD_HANDOFF_PASS`
- 02:18 env-restore: all mounts + module + payload hashes OK (substance pass; `N37_ENV_RESTORE_RC=1` was the known findmnt quirk, `/proc/mounts` authoritative)
- 02:21 first unit start: `N37_GFX_PREFLIGHT_FAILED=VKCUBE_MISSING` — root_squash maps root→nobody; `home/` is 700/uid1000. Fixed by staging vkcube via `setpriv uid1000 tar` into tmpfs. restore-gfx.sh ran cleanly on the failed unit.
- 02:22 second unit start — serial held by blocking `systemctl start` (expected for oneshot); observability via NFS stream + bound ping + watcher
- ~02:22→~02:32 workload active; vkcube log: `Selected GPU 0: Turnip Adreno (TM) 630 … driverVersion 109060099 (26.2.3)`
- 02:32 client timeout-killed at 600s → gamescope exited rc=0 → ExecStopPost restore ran (fbcon green text visible on screen)
- unit `Result=exit-code ExecMainStatus=1` — expected: client.rc=124 ≠0 by design (timeout bound), not a defect

## Evidence

| channel | result |
|---|---|
| USB PnP watcher (`usb_enum_watch_gfx.jsonl`) | **0 transitions** across the entire run (heartbeats only) |
| Interface-bound ping (`ping -S 192.168.7.1`) | **900/900 OK @1ms**, zero FAIL (Mihomo TUN contamination eliminated by source binding) |
| UDC state (`/sys/class/udc/a600000.usb/state`) | `configured` at every 10s sample through i≥59 |
| NFS evidence stream | landed continuously `…/n37-gfx-stream/` i=0–59+ (mkdir -p fix worked) |
| dmesg tail (streamed) | **zero** vblank/DPU/timeout/dwc3 errors — clean |
| guard | PASS throughout; max zone ~45.9°C (vs 76°C in N36-R12); capacity 54→53% |
| client.rc / gamescope.rc | 124 (timeout bound hit) / 0 |

## What this rules in / rules out

RULED OUT as root cause: gamescope DRM backend, seatd, render-node grant,
firmware path, freedreno Vulkan load, 1080x2160 composition — all exercised
hard for 600s with a healthy link and clean dmesg.

RULED IN (narrowed): something specific to the Steam/FEX payload:
1. memory/page pressure (Steam+FEX+PV+WebHelper is far heavier than vkcube;
   thermal peak 76°C vs 46°C suggests a much larger power envelope)
2. FEX x86 emulation path (syscalls, signal handling, thunk traffic)
3. Steam runtime churn (WebHelper/CEF process storms, proxy traffic)

CAVEAT: vkcube does not reproduce Steam's memory footprint, IO pattern, or
thermal envelope; "display load" is exonerated but the test does not separate
memory pressure vs FEX-specific behavior — that needs the next single-variable
run.

## Not verified / uncollected

- gamescope.log DSI-1/mode post-checks skipped (worker rc≠0 by design)
- screen photo not taken post-restore (fbcon green text expected; user can confirm)
- exact which Steam-side mechanism kills USB — open

## Next candidates (one variable each)

a) memory-pressure client under same gamescope session (e.g. stress-ng/big
   allocation) — tests the RAM-pressure hypothesis
b) FEX running a trivial x86 workload under same gamescope — tests FEX path
c) cable/port swap — cheap control for physical-layer marginality (Code43
   signature), still unexcluded

## Reproduction notes

- scripts: `artifacts/N37-USB-IDLEHOST-R1-20261104/stage-next/gfx-r1/` +
  `stream-evidence-gfx.sh` + `units/n37-gfx-only.service`; staged via
  `stage-all-gfx.ps1` / `restage-gfx.ps1`
- serial helper: `serial-run.ps1` (param name must not collide with `$port` var)
- vkcube source: `host-candidates/n25-ram-graphics-r1-20261006/n9a-runtime`
  (aarch64); host copy → `…/n27-…/home/project-user`, device copy → `/run/n37/vkcube-rt`
