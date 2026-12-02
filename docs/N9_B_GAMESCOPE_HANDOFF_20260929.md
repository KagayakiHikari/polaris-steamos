# N9-B Gamescope — current run handoff (in progress)

Scope: one unfinished milestone, nested Gamescope on the already accepted Weston/Turnip stack. This document is provisional until the final acceptance record is written. Do not interpret offline closure or Weston startup as Gamescope PASS.

## Frozen inputs and current boot

2026-09-29, host timestamps use UTC+08:00 (Asia/Shanghai configuration), not device location. Device wall clock is not authoritative. Fresh RAM boot evidence: `artifacts/N9-B-LIVE-20260929-135852/`. Frozen N7-A graphics image SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`. N5C switchroot/Arch/stage/setup/handoff ran once each; see 20260929-135914 through 135956 captures in `artifacts/M1.7C-NETWORK-N5C/`.

N8B, N8C and N9A checksummed runtime archives were delivered to `/run` using a bound TCP receiver at phone 192.168.7.2:18889. Host source hashes are in `artifacts/N9-B-GAMESCOPE/live-r1/input-hashes.json`; extraction logs and commands are beside that file. No persistent installation, kernel/DTS change or phone storage write was requested or performed.

Weston starts with the frozen `launch-fixed.sh`, GL renderer FD630, kiosk shell, DSI-1 output and `/run/n8c-xdg/wayland-n8c` socket. `MESA_LOADER_DRIVER_OVERRIDE` is unset. PID1 remains systemd, zero failed units. Pre-Gamescope uptime 425.57 s: 5099 MiB available, swap zero, internal block writes zero; full counters are in `pre-gamescope.log`.

## Experiment boundary

N9-B adds only the Gamescope runtime and its necessary dependencies. Reuse the accepted Turnip ICD and Weston graphics host. First verify loader closure and command options, then a bounded nested Wayland run with a known client. Require Gamescope's device/backend initialization, client connection, actual visible image, exit status and post-run health. Do not claim native DRM Gamescope, Steam Gaming Mode, input/audio/HDR or long-term stability from a nested test.

Gamescope 3.16.31 requires at least one Xwayland server even with `--expose-wayland`; zero is rejected by this version. The native Wayland backend also initializes libdecor. These dependencies are being supplied from verified packages rather than silently installed into the frozen root.

## Final result

Pending live Gamescope execution. This file will be completed with first failure or acceptance, evidence, exact launch, hashes, cleanup and next step.

## Resumed session and first measured failure

After a user interaction pause, host time was 19:18 UTC+08. The same phone RAM boot was still running (uptime19160.05s), systemd running and raw sda–sdf counters unchanged. Afternoon timeout wrappers had stopped the temporary graphics/receiver processes. The serial session was revalidated before any new action.

Final R1 delivery archive `runtime-r1/n9b-gamescope-delta-r1.tar.gz` SHA256 `02776a347114e5f73683849dc815915af294b0e9a7fdb5f1160eb097887df2cd`; embedded launcher SHA256 `d81e5f86c9420c7af5da02461b1e0c504b8c5d564617d60c78b1f05ea1533d46`. Both matched on the phone. Earlier intermediate archives were rejected before deployment due to duplicate paths and incorrect plugin exclusions.

First live attempt was loader-only: `gamescope --version` exited127 for missing `libXext.so.6`. Actual phone ldd also identified libXxf86vm.so.1; Xwayland lacked libGL.so.1; Cairo plugin lacked libxcb-render.so.0. The prior offline closure used graphics files available in staging but omitted from the delivered N8B archive, so its missing_needed=[] result was insufficient. `live-r1/FIRST_FAILURE.md` preserves this correction. No Vulkan/backend initialization or Gamescope image had yet occurred.

SDL2-compat additionally names SDL3 as a required runtime-loaded dependency, which static DT_NEEDED walking does not detect. The additive correction is being prepared and verified against actual delivered archives. Existing N7A package provenance did not attest detached-signature verification; do not infer it from other signed milestone packages.

## Superseded by completed handoff

The final scoped result and remaining failures are recorded in [N9_B_GAMESCOPE_HANDOFF_20260930.md](N9_B_GAMESCOPE_HANDOFF_20260930.md). This 20260929 file remains an intermediate historical record, not the current acceptance statement.
