# N28 — Proton source and FEX readiness for Touhou Fantasia

Date: 2026-10-07 (Asia/Shanghai). Host-only source and inventory review. No binary was downloaded, run, copied, or installed; no Steam login, device, or service was accessed. Official web sources below were checked on 2026-10-07.

## Decision

Stage 10 remains **NOT READY / NOT VERIFIED**. The local Touhou Fantasia tree is present, but no Proton compatibility-tool path/version was supplied or found in the reviewed project inventory. No game or Proton process has run. The smallest later choice is to identify an already-installed Valve Proton tool from the Steam library, record its exact version and full tree/manifest hashes, then perform a host-only architecture and dependency audit before any game launch. Do not obtain a tool by downloading during this readiness step.

Valve's official [Proton repository](https://github.com/ValveSoftware/Proton) describes itself as source for advanced users and instructs users to obtain source and build it. Its README says most users should use Proton provided by the Steam Client; it also describes building a redistributable local build. The official [release page](https://github.com/ValveSoftware/Proton/releases) currently lists **Proton 11.0-2** as Latest, released on the page as “21 Aug 20:31” (the fetched page did not expose a year). Its notes list FEX-2607, Wine Mono 11.2.0, DXVK and vkd3d-proton updates. This is a version reference, not evidence that this binary is installed, present in Steam, suitable for this game, or runnable here. I could not verify a Valve-hosted complete binary tool tree and manifest to use directly from the source repository view. The official repository explicitly documents Steam Client distribution and local builds; no binary package was downloaded or independently audited.

Do not choose Valve's ARM64 Proton build for the existing x86 Steam-under-FEX route: Valve's README states that ARM64 builds cannot be used in x86 Steam running via FEX. A Proton 11.0-2 Steam-delivered compatibility tool is therefore a reasonable first version to inspect only if it is already available locally; its actual architecture, redistributable contents, and FEX usability still need verification. GE-Proton is only a fallback to consider after the Valve tool path is audited; it was not selected, fetched, or reviewed.

## Game and host evidence

The reviewed local game directory is `C:\SteamLibrary\steamapps\common\Touhou Fantasia` (content review limited to that supplied directory). `TouhouFantasia.exe` is native Windows **x86 PE32 / I386**, 637,952 bytes, SHA-256 `c203745bcf95cc737d5298ca11bd1407b4fb8af0c11a4a9394e0abea4694d5ad`. `UnityPlayer.dll` is also x86 PE32, Unity 2018.2.18.4542601. The tree includes x86 Mono runtime files and managed assemblies; it also has x86_64 Substance native plugins whose loading by the x86 process is not established. Static imports include OpenGL32, but the game’s actual renderer/API is unknown. See [Touhou content review](N27_TOUHOU_CONTENT_READINESS_20261006.md) and its detailed static review（本地归档）.

Existing local records establish a useful but incomplete substrate:

- FEX 2609.1-1~n passed scoped x86_64 and i386 guest execution checks; this is not Wine/Proton or game execution.
- An x86_64 FEX Vulkan/WSI workload and nested Gamescope display path have scoped evidence. That does not establish 32-bit Vulkan, the selected Proton graphics bridge, Unity’s actual renderer, or game rendering.
- Steam Runtime setup completed in the N27 R2 attempt (“Steam runtime environment up-to-date!”), but that attempt stopped at the 50.1 °C protection gate before GamepadUI. No pressure-vessel container has been tested with Proton in the current environment.
- Evdev/SDL controller layers have evidence, but Steam Input has not passed its UI mapping/reconnect tests.
- Speaker output is unverified; see [N27 speaker gate](N27_SPEAKER_GATE_REVIEW_20261006.md). Full Stage 10 sound acceptance is blocked until Stage 7 establishes a safe, working Linux speaker path.

Relevant records: [N27 execution handoff](N27_STEAM_EXECUTION_HANDOFF_20261007.md), [N27 Steam Input/Proton readiness](N27_STEAM_INPUT_PROTON_READINESS_20261006.md), and [Stages 8–11 contract](N25_STEAM_GAMING_STAGES_8_TO_11_20261006.md).

## FEX, Proton, and runtime requirements

| Layer | Evidence-backed requirement | Current status / gate |
|---|---|---|
| Guest architectures | FEX’s official setup guide requires an x86-64 RootFS on AArch64; it may or may not include 32-bit compatibility libraries. FEX’s Steam page says Steam’s primary application is 32-bit and discusses the special 32-bit-on-AArch64 support constraints. This game executable and UnityPlayer are PE32, so the selected Proton/Wine tool must support a 32-bit Windows process. Audit the actual tool and guest ABI rather than infer its Linux ELF closure from the PE bitness alone. | FEX i386 and x86_64 usermode checks exist; selected Proton absent; Wine PE32/WoW64 support and its exact x86/x86_64 guest library closure are unknown. |
| Proton/Wine | Valve Proton is a Steam compatibility tool based on Wine and bundled components. A reproducible pin requires exact tool version, full directory/archive identity, tool manifest, architecture and component hashes (including Wine, DXVK/vkd3d and bundled helpers). | No local Proton path/version/package is available for inspection. GitHub source/tag alone is not a redistributable installed tool. |
| Steam Runtime / pressure-vessel | Valve’s Steam Runtime project states Proton 11 and newer use Steam Runtime 4; Proton 8–10 use Steam Runtime 3 (sniper). The matching runtime is normally acquired into the Steam library by Steam when a game/tool requiring it is installed. FEX’s Proton page warns that pressure-vessel interactions require adequate FEX support and may take time to set up. | R2 setup/pins were accepted, but no Proton/SRT4 pressure-vessel container has been launched. Current Steam UI gate remains open. Confirm the actual container and runtime version from local files/logs for the selected tool. |
| Graphics | Proton graphics must be audited for the actual Unity API and selected path (e.g. WineD3D/OpenGL or DXVK/Vulkan); do not infer from a static OpenGL32 import. DXVK/Vulkan requires a functioning guest-to-host graphics bridge, correct driver libraries/dispatch and 32-bit process compatibility where the selected pipeline requires it. | x86_64 FEX Vulkan/WSI and vkcube evidence is only a substrate check. No 32-bit Proton graphics, DXVK, Unity game renderer, frame, or display acceptance. |
| Input | The expected Steam input/control path includes Steam client mapping plus Wine/Proton game input, not just the physical HID or SDL layer. | Device/SDL evidence exists; GamepadUI has not passed and Steam Input is unverified. No game control evidence. |
| Audio | The game’s Wine audio backend must ultimately reach a working Linux speaker PCM with controlled output. | Stage 7 TAS/speaker path is NOT VERIFIED and the probe remains HOLD; no game sound acceptance. |
| Prefix and storage | Proton requires a writable per-game Wine prefix and other caches/state; the user content tree also contains saves/settings. Keep any later prefix and game writes isolated and budget storage/memory before launch. | Exact tool, prefix location, Steam AppID/manifest, free memory and chosen writable scope for a game run are not established here. |

The FEX project’s official [RootFS guide](https://wiki.fex-emu.com/index.php/Development:Setting_up_RootFS) says an AArch64 host requires an x86-64 rootfs, with 32-bit libraries optional at the rootfs level. For this PE32 target, that generic statement is not sufficient to decide what the chosen Proton tool will need: modern Wine layouts can differ, so the selected tool’s actual architecture and runtime dependencies must be inventoried. The official [FEX Proton page](https://wiki.fex-emu.com/index.php/Proton) documents Steam-selected Proton execution, pressure-vessel interaction, and Vulkan/DXVK driver prerequisites; it is operational guidance, not a Polaris compatibility result.

The Steam Runtime source records version mapping and that Steam obtains the matching runtime in the library when a requiring game/Proton version is installed: [ValveSoftware/steam-runtime](https://github.com/ValveSoftware/steam-runtime). Do not substitute the already-prepared Steam Runtime 1 manifest for the selected Proton tool or its required Steam Runtime container.

## Minimal next choice and order

1. After the Stage 8 client/UI gate is actually met, inspect only the user-authorized Steam library paths for an existing Valve Proton tool. Record the displayed version and exact local directory; hash its full manifest/tree and preserve the included license notices. If no tool exists, stop and ask root to select an authorized acquisition route; this review itself performs no acquisition.
2. For that exact tree, audit the compatibility-tool metadata and entry script; identify Linux ELF architectures for Proton/Wine helpers, embedded 32-bit Windows support, bundled DXVK/vkd3d, required Steam Runtime generation, pressure-vessel/namespace assumptions, and FEX invocation compatibility. Check requirements against the current guest and project evidence. Reject ARM64 Proton for x86 Steam-under-FEX as Valve documents.
3. Confirm a writable, isolated prefix/content plan and storage budget; inspect the specific Steam app manifest only if authorized. Keep saves and install contents protected. Resolve whether the x86 process attempts to load either x86_64 Substance plugin before deciding that static mismatch is a blocker.
4. Review rendering and input/audio gates individually. First launch, if later approved, should be bounded and use one selected Valve tool/build; capture the first failing stage and runtime logs. Do not count Steam UI success, FEX i386/x86_64 checks, or an x86_64 vkcube as a Touhou/Proton pass.
5. Stage 10 acceptance is separate evidence for game process launch, sustained real game image, controls, actual speaker sound, and normal exit/display restore. An audio failure remains a failed/open Stage 7 dependency even if the picture works.

## Official primary sources checked on 2026-10-07

- Valve Proton source, installation and architecture notes: [ValveSoftware/Proton README](https://github.com/ValveSoftware/Proton) (source acquisition/build; Steam-provided Proton; local build layout; ARM64 build limitation under x86 Steam/FEX).
- Valve release/version reference: [Proton releases](https://github.com/ValveSoftware/Proton/releases) (page lists Proton 11.0-2 as Latest on access; release page displays 21 Aug 20:31; notes mention FEX-2607).
- Valve runtime versions/distribution: [ValveSoftware/steam-runtime README](https://github.com/ValveSoftware/steam-runtime) (Proton 11+ → Steam Runtime 4; automatic library installation; source and binary runtime repository).
- FEX guest environment: [FEX setup RootFS guide](https://wiki.fex-emu.com/index.php/Development:Setting_up_RootFS) (x86-64 guest rootfs on AArch64; 32-bit libraries may be included or omitted).
- FEX Steam context: [FEX Steam page](https://wiki.fex-emu.com/index.php/Steam) (32-bit Steam application and AArch64/FEX caveats).
- FEX Proton context: [FEX Proton page](https://wiki.fex-emu.com/index.php/Proton) (pressure-vessel interaction and Vulkan prerequisite).

GE-Proton is not part of the primary-source pin or selected choice. It remains a possible third-party fallback only after the Valve package and first failure are understood; no GE build was downloaded or reviewed.
