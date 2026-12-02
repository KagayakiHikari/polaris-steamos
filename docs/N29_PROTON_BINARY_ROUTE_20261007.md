# N29 — Proton binary acquisition route for Stage 10

Date: 2026-10-07 (Asia/Shanghai). Host-only source review. No SteamCMD/Steam was run; no archive or game was downloaded/copied/extracted; no account/login, device, or service was accessed. Release metadata only was read from official Valve/FEX/maintainer endpoints.

## Decision

**Valve route: no documented anonymous SteamCMD path was found for acquiring the complete Proton compatibility-tool binary. Do not guess an AppID or try anonymous app updates.** Valve's Proton README directs normal users to Proton distributed by the Steam Client and presents GitHub as the source/build route. Valve's Steamworks documentation describes SteamCMD anonymous access for dedicated-server packages when the app owner explicitly includes a server in the anonymous SteamCMD package; it does not describe Proton tool distribution through that route. The Steam Client remains the primary supported acquisition path once its UI/thermal gate is passed and root authorizes that acquisition.

**Explicit third-party fallback: GE-Proton11-7 x86_64** is an available, fixed release archive from the maintainer's official GitHub release page. Its metadata gives an exact asset URL, size, and SHA-256. It is not Valve-supported, has not been fetched or audited locally, and its FEX/pressure-vessel runtime remains unverified. Keep this only as a contingency after the Valve/Steam-client route is unavailable or fails with a captured first error.

## Valve and SteamCMD findings

- Valve's [Proton README](https://github.com/ValveSoftware/Proton) says most users should use Proton provided by Steam Client; it explains acquiring Proton source from GitHub and building a local redistributable. It documents ARM64 builds, but explicitly says those builds cannot be used in x86 Steam running via FEX. Thus this Polaris x86-Steam-through-FEX design requires the x86_64 Proton tool path if Proton is selected.
- The Valve [`steam-runtime` README](https://github.com/ValveSoftware/steam-runtime) says Steam downloads the runtime container required by an installed game or Proton version into the Steam library. Proton 11+ uses Steam Runtime 4. That supports acquisition via Steam Client, not a claim that Proton's complete tool archive is anonymously downloadable by SteamCMD.
- Valve Steamworks [dedicated server distribution documentation](https://example.invalid/redacted) states anonymous SteamCMD availability is enabled by including the server app and depots in the anonymous SteamCMD package. I found no official Valve source extending that entitlement or delivery flow to Proton compatibility tools.
- The official Proton release page provides version/release notes, but it is not documented as a full x86_64 Steam compatibility-tool installation source. A Git tag/source archive is not equivalent to the installed redistributable tree (tool metadata, Proton/Wine binaries, runtime pieces, and manifest).

**Conclusion for SteamCMD:** NO-GO as a documented, pinned Proton acquisition route. This review did not attempt the potentially unauthorized/unsupported fetch. If root wants to revisit, first obtain an official Valve statement or Steam Client access to the tool; do not test speculative Proton AppIDs anonymously.

## Third-party fallback artifact: exact metadata

GitHub REST release metadata for the maintainer-owned [`GE-Proton11-7` release](https://github.com/GloriousEggroll/proton-ge-custom/releases/tag/GE-Proton11-7) was read on 2026-10-07. It identifies the release as published **2026-09-16 02:28:16 UTC**, latest at the time of lookup, tag `GE-Proton11-7`, commit `c191f35`.

| Asset | Release URL | Size | API SHA-256 |
|---|---|---:|---|
| x86_64 complete archive | [GE-Proton11-7-x86_64.tar.gz](https://github.com/GloriousEggroll/proton-ge-custom/releases/download/GE-Proton11-7/GE-Proton11-7-x86_64.tar.gz) | 563,784,602 bytes (537.6 MiB) | `c5448b76a230384e2d7bc6beb5ccb97bafb7e2c3b6c527cb03a1a546bbcb00a0` |
| x86_64 SHA-512 checksum sidecar | [GE-Proton11-7-x86_64.sha512sum](https://github.com/GloriousEggroll/proton-ge-custom/releases/download/GE-Proton11-7/GE-Proton11-7-x86_64.sha512sum) | 158 bytes | Sidecar asset SHA-256 `89936b3063e13107b8a5b5433f73675ff97dd24284f60af965c8c6018dced21f` |
| aarch64 complete archive (reference only; **not suitable for this x86 Steam/FEX route**) | [GE-Proton11-7-aarch64.tar.gz](https://github.com/GloriousEggroll/proton-ge-custom/releases/download/GE-Proton11-7/GE-Proton11-7-aarch64.tar.gz) | 645,786,140 bytes (615.9 MiB) | `b77ac906186568c2f3c66674b85c712b145ccf73ff2718a50dd7bf6248b67ba3` |

The release's x86_64 checksum sidecar asset is 158 bytes; its **content/SHA-512 value was not fetched**. The archive SHA-256 above is the digest field supplied directly by GitHub's official release asset metadata. The direct release URL and metadata are fixed to the same release/tag. Do not treat release metadata as a local hash check; a later authorized download must independently verify the bytes against the digest and sidecar.

The maintainer's [GE-Proton README](https://github.com/GloriousEggroll/proton-ge-custom) instructs users to download a release tarball into Steam's `compatibilitytools.d` and restart Steam, and the repository marks the project as an independent fork (not affiliated with Valve). Its release automation distinguishes `x86_64` and `aarch64` artifacts. The x86_64-named archive is the only plausible GE artifact for this x86 Steam under FEX route; archive contents/ELF closure have not been inspected, so architecture suitability is a candidate pending local audit rather than a pass.

## FEX compatibility and remaining gates

- FEX's [Proton guide](https://wiki.fex-emu.com/index.php/Proton) documents launching a Proton game through Steam, warns that pressure-vessel/FEX setup can take time and calls out a minimum FEX-2207 for certain pressure-vessel errors; it also says Vulkan-capable drivers are required for DXVK games. Polaris has FEX 2609.1-1~n, so it exceeds that stated minimum by version, but that alone does not prove current container compatibility.
- Valve's [Steam Runtime documentation](https://github.com/ValveSoftware/steam-runtime) maps Proton 11+ to Steam Runtime 4. Steam Client R2 completed the Steam runtime setup/pins, but there is no Proton-selected Steam Runtime 4 pressure-vessel launch evidence in this project.
- The game `TouhouFantasia.exe` and `UnityPlayer.dll` are x86 PE32; the user data review also found x86 Mono runtime and x86_64 Substance native plugins whose loading has not been established. The exact Proton archive must be inspected for Wine 32-bit Windows process support and the Linux guest x86/x86_64 helper/library closure. FEX's x86_64 and i386 checks do not answer this Proton-specific question.
- Existing FEX x86_64 Vulkan/WSI and vkcube work is a substrate only. No 32-bit Proton graphics path, DXVK/WineD3D path, selected Unity renderer, or real game image has been tested.
- Steam Input remains NOT VERIFIED. Existing HID/SDL checks do not establish Steam UI mapping or the game receiving controls.
- Stage 7 speaker/audio remains NOT VERIFIED; see [speaker gate review](N27_SPEAKER_GATE_REVIEW_20261006.md). Full Touhou sound acceptance remains blocked on a safe speaker PCM path.
- No Proton executable, runtime, prefix, or game process has been tested; game AppID/manifest, chosen prefix/write location, storage/memory budget, saved-content protection and launch/exit boundary remain open.

## Smallest next selection

1. Finish the active CPU-sustained test and the Stage 8 Steam Client/UI gate first; this review does not authorize starting either a Steam tool download or Proton/game run.
2. Once authorized and within the thermal gate, prefer the Valve Steam Client's Proton tool and allow Steam itself to acquire its matching runtime. Capture the exact tool version, tool manifest, runtime generation/version, directory/tree hashes, and package architecture. If unavailable, stop and let root choose whether to accept the GE third-party fallback.
3. If GE is selected, pin exactly `GE-Proton11-7-x86_64.tar.gz` above; after explicit acquisition authorization, download only to an isolated host staging folder, verify the GitHub API SHA-256 and maintainer checksum sidecar, enumerate the archive safely, and audit compatibilitytool metadata, Wine 32-bit support, ELF architecture, DXVK/vkd3d, pressure-vessel expectations, and licenses before any staging to the target.
4. Only when the exact Proton/runtime tree and guest closure pass offline review should root design a single bounded game launch. Preserve the current user game source; isolate any writable copy/prefix. Do not treat Steam UI, x86 FEX execution, or vkcube as a Proton/Touhou pass.

## Sources read on 2026-10-07

- [ValveSoftware/Proton README](https://github.com/ValveSoftware/Proton) — source/build versus Steam-provided tool; ARM64-under-x86-Steam/FEX limitation.
- [ValveSteamWorks dedicated server distribution](https://example.invalid/redacted) — anonymous SteamCMD package scope for dedicated server apps.
- [ValveSoftware/steam-runtime README](https://github.com/ValveSoftware/steam-runtime) — runtime versions and Steam Client delivery.
- [FEX-Emu Proton guide](https://wiki.fex-emu.com/index.php/Proton) — pressure-vessel and graphics prerequisites.
- [GE-Proton11-7 release page](https://github.com/GloriousEggroll/proton-ge-custom/releases/tag/GE-Proton11-7) and maintainer README — exact third-party archive route and compatibilitytools.d install model.
- [GE-Proton11-7 release API metadata](https://api.github.com/repos/GloriousEggroll/proton-ge-custom/releases/latest) — publication timestamp, asset sizes and SHA-256 digest metadata.

At the time of the initial route review no SteamCMD, Valve Proton, GE-Proton, Steam login, account content, or game was run or downloaded. A later host-only GE package preparation is recorded in the addendum below.


## 2026-10-07 host-only binary preparation addendum

Root selected an authorized preparation-only GE fallback while keeping Valve Steam Client delivery primary. The maintainer's GE-Proton11-7 x86_64 release archive is staged at N29 candidate package（本地归档）. Received 563,784,602 bytes; local SHA-256 and SHA-512 both match the release metadata/sidecar. Non-extracting inventory found 94 x86_64 and 62 i386 ELF objects and no lexical archive path escapes. The package and exact audit boundaries are recorded in its review and SHA manifest.

This preparation does not establish installed Proton, pressure-vessel/SRT4 operation, a usable Wine/FEX closure, Proton launch, or game compatibility. The archive remains unextracted and has not been installed, copied to the phone, or executed. Do not count it as Steam, Proton, Touhou, graphics, input, or audio PASS.
