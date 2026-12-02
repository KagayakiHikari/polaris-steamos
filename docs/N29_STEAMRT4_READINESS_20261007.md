# N29 — Steam Runtime 4 direct-acquisition readiness

Date: 2026-10-07 (Asia/Shanghai). Host-only source and metadata review. No large runtime archive was downloaded, extracted, or executed; no phone, Steam service, or account was accessed.

## Finding

A full Steam Linux Runtime 4 compatibility-tool directory is directly downloadable from Valve's public `repo.steampowered.com` image repository. This is a documented route for the *runtime tool*, distinct from SteamCMD anonymous acquisition of Proton itself. The archived GE-Proton11-7 manifest uses `require_tool_appid=4183110`; Valve identifies AppID 4183110 as Steam Linux Runtime 4.0. This field therefore requests the SRT4 container runtime, not a Proton package.

Valve's official runtime bug-reporting guide explicitly says a `SteamLinuxRuntime_4.tar.xz` downloaded from the images repository can be unpacked, renamed, and selected as an alternate runtime. The official README also says all Steam Runtime software is available in source and binary form from Valve's repository. Steam Client remains the primary supported delivery path; direct archive retrieval is a viable, documented host-preparation fallback if root later chooses it.

## Current Valve release metadata

I read the repository's small pointer and metadata files over HTTPS on 2026-10-07. The moving pointers currently resolve as follows:

| Channel | Release | Archive | Size | SHA-256 from that release's `SHA256SUMS` |
|---|---|---|---:|---|
| Public stable | `4.0.20260805.254769` | [`SteamLinuxRuntime_4.tar.xz`](https://repo.steampowered.com/steamrt4/images/4.0.20260805.254769/SteamLinuxRuntime_4.tar.xz) | 164,895,128 bytes | `3226d8234e7c0542ee767837832bfb1dad5e5e2dc944ec97eb221b437f6b9349` |
| Public stable, ARM64 | `4.0.20260805.254769` | [`SteamLinuxRuntime_4-arm64.tar.xz`](https://repo.steampowered.com/steamrt4/images/4.0.20260805.254769/SteamLinuxRuntime_4-arm64.tar.xz) | 90,057,008 bytes | `caa4b3bc3aad1cac43d94dbd802a963c13ed63ea1c414f04669ae402af505adf` |
| Public beta | `4.0.20260928.262390` | [`SteamLinuxRuntime_4.tar.xz`](https://repo.steampowered.com/steamrt4/images/4.0.20260928.262390/SteamLinuxRuntime_4.tar.xz) | 165,046,124 bytes | `4f48ea7fb5e4bc170d9f9e1f16cf22e15af4c5b9ebef7f3ad5b87563e11a4f5a` |
| Public beta, ARM64 | `4.0.20260928.262390` | [`SteamLinuxRuntime_4-arm64.tar.xz`](https://repo.steampowered.com/steamrt4/images/4.0.20260928.262390/SteamLinuxRuntime_4-arm64.tar.xz) | 90,327,048 bytes | `315945b5dd83d091248181354544f72cce8de8673bc9f5201737dc4a59afd737` |

The release's `VERSION.txt` and `BUILD_ID.txt` both contain the release number. Stable UUID: `00000000-0000-4000-8000-000000000028`; beta UUID: `00000000-0000-4000-8000-000000000029`. The exact stable and beta metadata URLs are [`stable SHA256SUMS`](https://repo.steampowered.com/steamrt4/images/4.0.20260805.254769/SHA256SUMS), [`beta SHA256SUMS`](https://repo.steampowered.com/steamrt4/images/4.0.20260928.262390/SHA256SUMS), [`stable VERSION.txt`](https://repo.steampowered.com/steamrt4/images/4.0.20260805.254769/VERSION.txt), and [`beta VERSION.txt`](https://repo.steampowered.com/steamrt4/images/4.0.20260928.262390/VERSION.txt). Versioned URLs plus SHA256SUMS are preferable to mutable `latest-*` aliases for any later staging.

The host is AArch64, but the workload is x86_64 Steam/GE Proton under FEX, so host wrapper architecture and guest runtime architecture must be checked separately. Both stable archives were later staged and inventoried without extraction; see the candidate review（本地归档）. Static contents make the unsuffixed package a stronger candidate (it contains x86_64/i386 runtime ELF payload and an AArch64 pressure-vessel wrapper), while the arm64 archive contains only AArch64 ELF objects. Neither combination has been exercised through the actual FEX rootfs, so runtime selection remains unverified.

## How the runtime is entered

Valve describes the container runtime as pressure-vessel plus a runtime library environment. Its runtime report identifies `steamapps/common/SteamLinuxRuntime_4` as the installed directory and recommends `STEAM_LINUX_RUNTIME_LOG=1` for runtime diagnostics; `STEAM_LINUX_RUNTIME_VERBOSE=1` and `PRESSURE_VESSEL_VERBOSE=1` provide further details. FEX's Proton page documents using Steam to launch Proton through pressure-vessel, notes that first container construction may take minutes, and gives `PRESSURE_VESSEL_SHELL=instead` as an interactive diagnostic option. The official archive instructions say to unpack the tar, rename its directory, place it under `steamapps/common`, and select it in the runtime test UI. That is sufficient to confirm this is a complete runtime-tool download path, but this host-only review did not test its invocation or declare any FEX compatibility pass.

## FEX and kernel prerequisites to gate before launch

- FEX's [Proton guide](https://wiki.fex-emu.com/index.php/Proton) says pressure-vessel errors about missing `lib64` files or adverbs can indicate FEX older than FEX-2207. It also calls out `/usr/lib64` availability and a correctly prepared/broken-chroot root filesystem as possible requirements; its own page labels that diagnosis not fully triaged. Confirm these against the actual root image before attempting a game launch.
- The same guide says DXVK titles require a sufficiently capable Vulkan driver on the AArch64 system. Existing x86_64 `vkcube` or host Vulkan success is not evidence that the selected Proton container, 32-bit game, or game itself works.
- Valve's [Steam Runtime known-issues](https://github.com/ValveSoftware/steam-runtime/blob/master/doc/steamlinuxruntime-known-issues.md) says the container runtime requires unprivileged user namespaces, unless a compatible setuid bubblewrap path is available. The documented `kernel.unprivileged_userns_clone=1` workaround applies to distributions carrying that sysctl; the required generic check is whether ordinary-user namespace creation/bubblewrap succeeds. Do not infer it from kernel config alone.
- Preserve the project's FEX rule: the Valve Proton README says ARM64 Proton builds cannot be used in x86 Steam running under FEX. The selected Proton tool must therefore be x86_64, and the PE32 game still needs the 32-bit Wine/runtime and graphics closure inside that setup.
- Valve's SRT4 runtime is not the Steam Client and doesn't provide missing Steam Client services. `4183110` in GE-Proton11-7's compatibility-tool manifest means its matching runtime dependency; Steam Client installation is the supported path for resolving/installing that tool relationship.

## Recommendation for root

Keep Steam Client as primary. Both version-pinned stable SRT4 archives are staged in the candidate review（本地归档）; do not choose the ARM64 archive merely because the host is ARM64. First run the small host-wrapper/guest-runtime probe described there to prove the SRT selection, FEXRootFS visibility, user namespaces, and pressure-vessel path. Obtain/install x86_64 GE Proton through the separately reviewed package route; the SRT4 tar is not Proton. Only after the container probe passes should root consider a bounded launch of the actual Touhou executable.

## Sources

- Valve, [Steam Runtime image repository index](https://repo.steampowered.com/steamrt4/images/), and versioned stable/beta archive and checksum files linked above; pointer contents and HTTP sizes read 2026-10-07.
- Valve, [`steam-runtime` README](https://github.com/ValveSoftware/steam-runtime) — runtime app IDs, binary/source distribution, and Steam Client installation route.
- Valve, [Reporting Steam Linux Runtime bugs](https://github.com/ValveSoftware/steam-runtime/blob/master/doc/reporting-steamlinuxruntime-bugs.md) — runtime composition, diagnostics, and direct archive selection instructions.
- Valve, [Steam Linux Runtime known issues](https://github.com/ValveSoftware/steam-runtime/blob/master/doc/steamlinuxruntime-known-issues.md) — user namespace requirement.
- FEX-Emu, [Proton guide](https://wiki.fex-emu.com/index.php/Proton) — FEX/pressure-vessel notes and graphics prerequisite.
- Local package evidence: `artifacts/N29-PROTON-CANDIDATE-R1-20261007/archive-metadata.txt` contains GE-Proton11-7's `require_tool_appid=4183110`; Valve's AppID mapping is independently stated in its runtime reporting guide.

## 2026-10-07 candidate inventory addendum

Both version-pinned stable Valve archives are now staged and SHA-256 verified at the candidate review（本地归档）. Static inventory shows the unsuffixed archive contains x86_64/i386 SteamRT4 platform files and an AArch64 pressure-vessel subtree; the arm64-only package contains AArch64 ELF content. However, the runtime launcher's architecture dispatch references `pressure-vessel-amd64` for an x86_64 selection and that path is absent from both tar listings. The ARM64-vs-guest combination is therefore unresolved until a small FEXRootFS/container probe proves which launcher path Steam uses and whether it resolves. No tar was extracted or executed.

### SRT4 helper detail correction

The static inventory also found bundled `srt-bwrap` helpers: x86_64 under the default pressure-vessel subtree and AArch64 under `pressure-vessel-arm64`, both mode 0755. Earlier wording that no `bwrap` executable appeared referred only to standalone `bwrap`/`bubblewrap` filenames; it should not be read as absence of the runtime's internal helper. These ordinary helpers do not establish that the required unprivileged namespace operation succeeds on the target kernel/rootfs.
