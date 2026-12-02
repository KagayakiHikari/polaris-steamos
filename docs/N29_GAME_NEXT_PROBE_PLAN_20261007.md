# N29 Game next-probe plan — Steam, FEX and PE32 readiness

Date: 2026-10-07. Host-only planning based on existing evidence and the pinned local GE/SRT4 archive audits. No Steam, Proton, Wine, or game process was run; no archive was extracted; the user-provided game directory and private Steam state were not accessed. Root retains all device and architecture decisions.

## Current evidence boundary

| Layer | Evidence | Still open |
|---|---|---|
| FEX guest execution | N20 scoped, same-boot x86_64 and i386 static/dynamic libc plus explicit guest child-exec, FEX 2609.1, no binfmt. | Current boot/rootfs availability; Wine, Steam, container and game behavior. |
| x86_64 guest graphics | N22 guest Turnip compute and N23/N24 x86_64 Vulkan WSI/Gamescope slices. | i386 Vulkan/OpenGL, Proton graphics bridge, and Touhou's actual renderer. N22 explicitly did not prove native Vulkan thunking. |
| Steam | N27 R1 reached “Updating Steam runtime environment...” then was stopped at the unchanged thermal guard before GamepadUI appeared. | A visible GamepadUI and normal session exit; Steam Input mapping is separately unverified. |
| Proton candidate | Pinned GE-Proton11-7 x86_64 package is staged and has a non-extracting identity/member audit. It contains both x86_64/i386 ELF payloads and Wine Vulkan modules for both Unix architectures. | Package installation, Wine dependency closure in the current FEX rootfs, SRT4 launch, 32-bit renderer/driver, prefix setup, game launch. It is an independent third-party candidate, not Valve-supported Proton. |
| Steam Runtime 4 | Version-pinned Valve stable archives for 4.0.20260805.254769 are staged and byte-verified. | Actual Steam/FEX selection, wrapper dispatch, namespace/container launch and guest ABI closure. |
| Game/audio/input | N27 inventories the exact user-provided Touhou content as x86 PE32; Steam app registration and actual renderer are unknown. | No game process, Steam Input pass, or speaker/audio output pass. |

Primary records: [Proton route and GE review](N29_PROTON_BINARY_ROUTE_20261007.md), [SRT4 readiness](N29_STEAMRT4_READINESS_20261007.md), GE package review（本地归档）, SRT4 archive review（本地归档）, [N20 FEX](N20_FEX_TARGET_RESULT_20261004.md), [N22 guest Vulkan](N22_FEX_GPU_COMPUTE_HANDOFF_20261005.md), [N27 game-content inventory](N27_TOUHOU_CONTENT_READINESS_20261006.md), and [Steam/Input stage contract](N27_STEAM_INPUT_PROTON_READINESS_20261006.md).

## Architecture interpretation from the pinned SRT4 contents

The candidate chain has two different architecture roles:

```text
AArch64 kernel + Polaris host environment
  └─ x86_64 Steam/GE-Proton launcher under FEX
       └─ SRT4 entry point / pressure-vessel container setup
            ├─ candidate host-side container launcher: native AArch64 pressure-vessel
            └─ x86_64/i386 SteamRT4 platform + x86 GE Wine processes under FEX
                 └─ Touhou Fantasia PE32 process (only in a later, separate gate)
```

This is the best-supported *candidate* route, not a demonstrated run. The unsuffixed stable archive contains the x86_64 and i386 SteamRT4 platform (`steamrt4_platform_4.0.20260805.254769`: 1,062 x86_64 and 533 i386 ELF files) and a native AArch64 pressure-vessel subtree. That subtree contains AArch64 `pressure-vessel-wrap`, `aarch64-linux-gnu-exec` and `srt-bwrap` helpers. The arm64-only archive's platform and default pressure-vessel payload are AArch64; it does not contain x86_64/i386 platform ELF payload and cannot alone provide the inspected x86 guest runtime.

The bundled `_v2-entry-point` explicitly documents the FEX-style split: when `STEAM_COMPAT_MACHINE_ARCHITECTURE`, `STEAM_COMPAT_EMULATOR` and `STEAM_COMPAT_GRAPHICS_PROVIDER` are present, it selects a pressure-vessel wrapper for the machine's real architecture, then calls the matching `*-exec` helper. For `aarch64-linux-gnu`, the unsuffixed archive has the corresponding `pressure-vessel-arm64` subtree and native helper; its comments say this escapes transparent x86 emulation. This makes the unsuffixed package the first candidate to test for x86 Steam under FEX.

Do not bypass one important dispatch gate: the same script maps `x86_64-linux-gnu` to `${here}/pressure-vessel-amd64`, but archive inventory found no such path in either package. Before selecting a candidate, record the actual three environment values and `PRESSURE_VESSEL_PREFIX`, confirm the chosen wrapper/helper paths exist, and read each executable's ELF machine. If the environment selects the missing path, stop at that first error. Do not fabricate a symlink or directory to make it pass.

The runtime bundles `srt-bwrap` (mode 0755) for the relevant architectures, not a standalone `bwrap` filename. Its non-setuid mode means the normal kernel unprivileged-user-namespace path must work; Valve documents a compatible setuid bubblewrap alternative on systems that provide one. Do not set sysctls, SUID bits, or capabilities as part of this probe. Verify the selected helper's actual execution path and test user-namespace creation as UID 1000. Do not infer this from kernel `.config` alone.

## Smallest staged sequence after the CPU phase

The current CPU campaign is independent of game acceptance. Do not add a Steam/Proton/game workload to the active CPU test; start these gates only after root's CPU and temperature boundary are clear.

1. **Steam UI path first.** Prefer the normal Steam Client route for discovering/obtaining its compatible Proton and `4183110` runtime relationship. Re-enter the existing non-root Steam UI stage under its unchanged temperature guard. Stop on sign-in/terms or any request for credentials; capture no typed text. A runtime update message is not GamepadUI success. Require visible UI and normal exit/display restore before calling the Steam UI stage complete. This does not imply Steam Input.
2. **Read-only runtime selection preflight.** In the same proposed user session, check the current boot ID and UID/GID 1000, current FEX executable/version, actual `FEX_ROOTFS` path and RO mount state, available memory, and runtime scratch/prefix capacity. Do not rely on `/run/n22-guest` existing just because N20/N22 used it; rebooted RAM mounts and services must be rechecked. For this host, FEX has previously used `FEX_ROOTFS=/run/n22-guest` with `FEX_HOSTFEATURES=disablesve`, but these are prior boot facts, not a current-session guarantee.
3. **Bounded non-root container smoke, no Proton or game.** Use the version-pinned stable *unsuffixed* SRT4 candidate and its documented entry point/test UI with a harmless command such as `/usr/bin/true`, under UID 1000 and a short timeout with TERM/KILL grace. Record the entrypoint variables, selected wrapper and helper realpaths/ELF architectures, `srt-bwrap` path, `STEAM_LINUX_RUNTIME_LOG=1`/`PRESSURE_VESSEL_VERBOSE=1` diagnostics, runtime release, exit code, and whether the command ran inside the `steamrt4` suite. Verify ordinary-user namespace/bubblewrap operation without changing policy. Stop at the first missing path, wrapper/ELF mismatch, namespace denial, FEX layout error (`/usr/lib64`, `/tmp`), container timeout, or nonzero status. This is the first functional blocker today; neither archive contents nor the old Steam update message closes it.
4. **Independent Wine prerequisite probe.** Only after step 3 passes, and before opening the game, root may choose the already-reviewed GE archive as a separate third-party Wine prerequisite. Keep the original archive untouched; if root authorizes its future extraction, use a new RAM-only staging path and isolated `WINEPREFIX`/`STEAM_COMPAT_DATA_PATH` under `/run`, never the game directory. A short bounded `wine --version` / `wine64 --version` or equivalent no-game probe can establish whether the i386 and x86_64 Wine loaders start under the selected runtime/FEX path. Record process ELF identity, first missing library, return code and prefix writes. This proves only Wine startup prerequisites: it is not Steam UI, Steam Input, Touhou, graphics, or audio acceptance.
5. **32-bit graphics gate before a game claim.** Touhou's main executable is PE32. GE's archive inventory confirms `files/lib/wine/i386-unix/winevulkan.so` and the x86_64 counterpart, but that is only Proton-side loader presence. Existing Polaris evidence proves x86_64 guest Turnip/Vulkan and WSI, not i386 Vulkan, i386 Mesa/Turnip, or an i386 host thunk. The exact game-selected renderer is not established by the static inventory. Require either a reviewed, bounded 32-bit Vulkan/GL smoke test with the actual i386 guest loader/ICD selected and its maps captured, or first establish that the game uses a different backend and validate that backend. Do not infer a native 32-bit Vulkan thunk from x86_64 `vkcube`, x86_64 compute, or `libvulkan-host` configuration. If no i386 driver closure is present, stop before a game run and keep the failure limited to that layer.
6. **Game, only after the above and root's separate go.** Keep the identified game source read-only and do not inspect/copy other user or Steam directories. Use a private scratch prefix/cache under `/run` with bounded size and a single Proton version. Preserve the actual game renderer selection and capture the first failing child/log; do not change Proton, renderer and prefix together. A direct `proton run` would be a standalone Wine/Proton launch and would not prove Steam app registration, GamepadUI or Steam Input. A Steam-launched session should be used for Steam-specific acceptance after the UI/input gates pass. Audio remains a separately open gate because speaker output is not yet accepted.

## First-failure ordering and stop result

The first unresolved functional node is SRT4/pressure-vessel dispatch and user-namespace container creation within the actual FEX rootfs. Prove the architecture handoff and benign command first. The next distinct node is GE Wine's x86_64+i386 execution; after that, the PE32 renderer's matching 32-bit graphics library/driver closure. If any layer fails, preserve its first error and stop—no parallel archive/channel/runtime fallback in the same attempt.

This plan does not authorize device interaction, service changes, archive extraction, Proton execution, a game launch, Steam login, user-input capture, audio playback, or a Steam Input claim. The eventual order remains CPU policy/test gates, Steam UI, no-game container/Wine/graphics prerequisites, and only then the single bounded game attempt chosen by root.
