# N6-B1 — MDSS GenPD diagnostic kernel experiment

Date: 2026-09-26  
Status: offline candidate reviewed; one authorized live RAM-only diagnostic boot completed and bounded rescue logs captured.  
Classification: `N6-B1 PARTIAL — GENPD PROVIDER EVENTUALLY READY; MDSS PROBE ENTERED; NO -110 OBSERVED`.

## Scope and controls

This is an instrumentation-only experiment for the N6-A / N6-A2 display finding: the MDSS path reports a timeout before entry to the actual `msm_mdss` probe, with GenPD attachment/provider readiness still unresolved. The diagnostic build adds tagged messages at platform probe identity/GenPD attach, GenPD provider lookup, deferred-probe timeout conversion, SDM845 DISPCC/GDSC registration, and `msm_mdss` probe entry.

The frozen source commit is `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`. Work was done in a detached diagnostic worktree and separate output directory. The original source tree remained clean at the same commit; frozen build outputs were not written. The source diff changes five files and adds only conditional logging for the Polaris MDSS device. No DTS, firmware, panel, power-domain topology, timeout, probe ordering, or driver functional behavior was intentionally changed. In `dispcc_sdm845_probe`, the existing probe call was assigned to a local variable so the result could be logged before returning the same result.

The build config is not byte-identical to the frozen config. Its only differences are `CONFIG_CC_CAN_LINK=y` (automatically detected Kconfig capability) and `CONFIG_LOCALVERSION_AUTO` disabled. The latter prevents the modified worktree from appending `-dirty`; `LOCALVERSION=-g85f1df2a4ec7` yields the exact existing rescue release, `7.1.0-rc1-sdm845-g85f1df2a4ec7`. This is required because the proven M1.3B rescue init checks `uname -r` before loading the versioned ACM modules. No functional driver option was changed.

## Build and artifact

The diagnostic kernel and DTBs built successfully with Ubuntu clang 18.1.3, `ARCH=arm64`, `LLVM=1`, and `-j4`. The patched translation units compiled. One unrelated warning remains in `drivers/gpu/drm/panel/panel-lg-sw43408.c`: unused `sw43408_unprepare`.

Candidate (RAM-only; never flash):

`artifacts/N6-B1-MDSS-GENPD-DIAG/boot-n6b1-mdss-genpd-diagnostic.img`

- Size: 13,922,304 bytes.
- SHA-256: `ed9e22ae9097bf311bc31b441e3a1754fbd831d6ab3e501557d7eed05ada452b`.
- Kernel release: `7.1.0-rc1-sdm845-g85f1df2a4ec7`.
- The appended Polaris DTB is byte-identical to the recorded M1.1B DTB (`e10e4eeb…34e6a2d0`).
- The M1.3B rescue ramdisk was reused byte-for-byte (1,810,674 bytes; SHA-256 `7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443`).
- Android boot image header: `ANDROID!`, version 1, page 4096, kernel address `0x8000`, ramdisk address `0x01000000`, tags `0x100`, no second-stage or recovery DTBO, and the proven M1.3B command line. Only the expected kernel payload size differs.
- The image is below the previously proven 16 MiB ceiling.
- Extracted kernel and ramdisk compare byte-for-byte to inputs; the DTB tail compares byte-for-byte to the built DTB; gzip checks passed.
- `artifacts/N6-B1-MDSS-GENPD-DIAG/SHA256SUMS` verifies all listed artifacts and review metadata.

## Live-device result

The exact frozen diagnostic image was rechecked immediately before use: 13,922,304 bytes and SHA-256 `ed9e22ae9097bf311bc31b441e3a1754fbd831d6ab3e501557d7eed05ada452b`. Fastboot listed exactly one device; read-only identity was `product=polaris`, `unlocked=yes`. One RAM-only `fastboot boot` returned `Sending OKAY`, `Booting OKAY`, exit code 0, host duration 409 ms. No persistent partition operation was performed.

`VID_18D1:PID_D001` appeared as USB serial COM3. A single bounded rescue command returned `RESCUE_ALIVE`, kernel release `7.1.0-rc1-sdm845-g85f1df2a4ec7`, and a bounded finite dmesg selection. A second bounded, read-only dmesg selection captured the detailed follow-on errors. Both captures are serial-redacted and stored under `artifacts/N6-B1-LIVE-20260926-150741/`.

### Marker sequence (kernel monotonic timestamps)

| Time (s) | Observation |
| ---: | --- |
| 0.328944 | MDSS GenPD attach entered |
| 0.328961 | `dispcc:MDSS_GDSC` lookup returned `rc=-2` (provider not registered); `defer=0` in the lookup trace |
| 0.328984 | attach returned `-517` (`-EPROBE_DEFER`) |
| 0.453–0.572 | repeated lookup `rc=-2` and attach `-517` while the provider was not yet ready |
| 10.725088 | SDM845 DISPCC provider probe entered |
| 10.730144 | MDSS_GDSC registration returned `rc=0` |
| 10.730178 | `N6B1_DISPCC_PROVIDER_READY` |
| 10.731526 | retried GenPD lookup returned `rc=0` |
| 10.731586 | attach returned `rc=0` |
| 10.731615 | `N6B1_MSM_MDSS_PROBE_ENTER` observed |
| 10.744379 | DSI PLL VCO prepare reported lock failure, status `0x00000000` |
| 10.786510 | firmware request `qcom/a630_sqe.fw` failed with `-2` (not found in this rescue environment) |
| 11.203400 | panel JDI DCS initialization reported `-22` |

`N6B1_MDSS_DEFER_TIMEOUT` was not observed. No `-110` / `ETIMEDOUT` appears in the bounded captured matches. Consequently, this run does **not** identify an exact runtime origin for the earlier N6-A `-110`; it shows the initial provider deferral eventually resolved, after which the real MDSS probe ran and later display initialization emitted different failures.

### Hypothesis and exact answers

- Initial `MDSS_GDSC` lookup: `rc=-2` before DISPCC registered the provider; subsequent lookup: `rc=0`.
- Provider registered: **yes**, registration returned `rc=0` at 10.730144 s and the provider-ready marker followed.
- Attach result: initially `-517` / `-EPROBE_DEFER`; after provider registration `0`.
- Timeout conversion: **no timeout conversion observed** in this run; the logged early `-517` is the normal deferred-probe result, not `-110`.
- `msm_mdss` probe entered: **yes**, at 10.731615 s.
- Exact `-110` origin: **NOT CAPTURED / NOT REPRODUCED**; none was present in the selected live log output.
- Hypothesis: the strong form “provider never becomes ready, attach times out before `msm_mdss` probe” is **falsified for this boot**. A temporary provider-readiness delay is confirmed, but it resolved.
- Current observed display blockers: DSI PLL failed to lock; `qcom/a630_sqe.fw` was unavailable to this rescue initramfs; panel DCS initialization returned `-22`. This instrumentation run did not alter firmware or driver behavior and does not prove which of these is the sole cause of the absent display.

Classification is therefore **PARTIAL**, not a claim that the earlier `-110` is explained. The next useful diagnostic should target the post-attach DSI/DPU path (first establish whether the `-110` reproduces in the same runtime context, then isolate PLL / firmware availability); do not patch or install firmware as part of this result.

## Safety accounting

| Operation | Count |
| --- | ---: |
| Fastboot visibility query | 1 |
| Read-only identity queries | 2 (`product`, `unlocked`) |
| `fastboot boot` | 1 RAM-only |
| Flash / erase / format / reboot / EDL | 0 |
| Device/COM access | one bounded COM3 rescue health/diagnostic capture and one bounded dmesg capture |
| UFS read / mount / write | 0 |
| Persistent device write | 0 |
| NFS / systemd / userspace handoff | 0 |

The N5C completion baseline and frozen N4B candidate remain unchanged. No NFS, systemd, display repair, firmware installation, module operation, or persistent device write occurred. This report does not authorize a second boot or any persistent write.
