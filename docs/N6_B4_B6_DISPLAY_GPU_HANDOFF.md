# N6 B4–B6 display and GPU handoff

Date: 2026-09-27  
Status: **N6 — ACTUAL DISPLAY SCANOUT + A630 BASIC COMMAND-SUBMISSION PATH VERIFIED IN TWO RAM-ONLY BOOTS**  
Branch: parallel N6 graphics development; N5C remains the authoritative minimal-systemd baseline.

The original reviewed handoff is preserved unchanged at `docs/N6_DISPLAY_GPU_B4_B6_HANDOFF_20260927.md`. This document merges its accepted conclusions into the project baseline and evidence index; it does not claim N6 complete.

## B4 — distinguish early PLL warning from display power-on

B4 logged orphan clock `disp_cc_mdss_pclk0_clk_src`, parent `dsi0_phy_pll_out_dsiclk`, early VCO rate 1,000,000,000 Hz, and result `-110`. That provider-registration/orphan-reparent event is **not equivalent to a formal display modeset PLL failure**. During the later formal display power-on path, VCO rate was 1,839,575,976 Hz, PLL returned `rc=0`, `pll_on=1`, and the DSI host reached power-ready.

B4 also directly localized the panel error: DCS was sent while host `power_on=0` and returned `-EINVAL (-22)`; bridge/host power-on began afterward. Thus the proven direct condition was panel prepare preceding upstream DSI host power-on, not simply a PLL that could never lock.

Evidence: `artifacts/N6-B4-LIVE-20260926-201912/diagnostic.txt`; artifact review and diagnostic package under `artifacts/N6-B4-DSI-CCF-DIAG/`. B4 image: 13,971,456 bytes, SHA-256 `bd693b82a487d6de594af13970cffcf388bab3c7c1f94cb5d7f16fca5b7f11eb`.

## B5 — panel prepare ordering

The matched driver is `drivers/gpu/drm/panel/panel-novatek-nt35596s.c`, compatible `jdi,fhd-nt35596s`. B5’s single functional change, after `drm_panel_init()` and before `drm_panel_add()`, is:

```c
pinfo->base.prepare_prev_first = true;
```

This orders upstream DSI bridge preparation/power-on before panel DCS. In the B5 live run, host became ready, formal PLL prepare succeeded, and DCS init `-22` did not recur. The user reported seeing text/image; no photo was collected, so that observation is not treated as the separate B6 color-bar scanout acceptance.

Patch: `artifacts/N6-B5-PANEL-PREPARE-ORDER/b5-only.patch` (one functional line). B5 image: 13,971,456 bytes, SHA-256 `ff5065fe6afcf553d9d5bf1f0fc123a99fe07f9270fa22075016f7f8e53b2707`. Live records: `artifacts/N6-B5-LIVE-20260926-202104/diagnostic.txt` and `display-state.txt`.

## B6 — firmware and test artifact

B6 preserved B5 kernel+DTB bytes and added reviewed firmware, licenses/provenance, and manually invoked test tools to the rescue initramfs. Tests were not auto-run by init. Do not use unchecked development-staging firmware as provenance.

| Initramfs path | SHA-256 | Evidence boundary |
| --- | --- | --- |
| `qcom/a630_sqe.fw` | `1c21b527d9183487cc550dabbb3f43e555df5a977a461934fc61f0635a9aa90c` | Direct runtime loaded evidence; linux-firmware commit `9b858e5bb58d7bf1fc4d8818cb9100aed6d46f6a` |
| `qcom/a630_gmu.bin` | `da8d9b1b1f5c1a0b311f32567093b4828f3c80031dd8435f91ac13c664e173a6` | Direct runtime loaded evidence; same linux-firmware commit |
| `qcom/sdm845/Xiaomi/polaris/a630_zap.mbn` | `c0a830808c7ae886e5a5b6dec48afb9c9805d0579d9cac498ebc36b8b06bedde` | Polaris-specific blob and provenance; no separate SCM-success log, so SCM success is not independently proven |

Artifact root: `artifacts/N6-B6-FIRMWARE-TOOLS/`. Image `boot-n6b6.img`, 14,589,952 bytes, SHA-256 `847280956d6080f5bfbfe70d0414a101f022e1de813a8621b537de30565db743`. B6 kernel+DTB are unchanged from B5; additions and their hashes are listed in `additions.json`. Review records: `artifact-review.json`, `unpack-review.txt`, `acceptance.json`, and `handoff-SHA256SUMS`. Provenance: `artifacts/N6-GPU-FIRMWARE-STAGING/verified/provenance.json` and the initramfs copy `usr/share/n6-firmware/provenance.json`.

## B6 — two independent live runs

| Result | Run 1 | Run 2 |
| --- | --- | --- |
| Evidence directory | `artifacts/N6-B6-LIVE-20260927-081705/` | `artifacts/N6-B6-REPEAT-20260927-082101/` |
| GPU | GPU_ID 630; CHIP_ID `0x6030002`; GMEM 1,048,576 bytes | Same identity and GMEM |
| Basic submission | GEM allocation/mapping; normal CP_NOP accepted; output fence signaled; `GPU_TEST_RC=0` | Same; `GPU_TEST_RC=0` |
| Framebuffer | `msmdrmfb`, 1080×2160, 32 bpp, stride 4352, size 9,400,320; CPU mmap pattern write, `FB_TEST_RC=0` | Same layout and successful CPU pattern write |
| User visual confirmation | Eight vertical color bars confirmed visible | Eight vertical color bars independently confirmed visible |

Accordingly, **ACTUAL LINUX DISPLAY SCANOUT — VERIFIED, REPRODUCED IN TWO INDEPENDENT RAM BOOTS**. The pattern was CPU-written framebuffer memory, not GPU rendering; console text may have overlaid the bars, so this is not a claim of an uncomposited GPU-generated image.

Also verified twice: **A630 BASIC COMMAND-SUBMISSION PATH** can allocate/map GEM, submit a normal CP_NOP and complete its output fence. No `MSM_SUBMIT_SUDO`, raw MMIO, UFS operation, or unrestricted wait was used. This is stronger than merely seeing `/dev/dri/renderD128`, but it does not establish GPU rendering. The test explicitly performed no draw, shader, GPU buffer write, scanout, or acceleration test.

Run-log hashes (also recorded in B6 `acceptance.json`):

- Run 1 GPU log: `C4EE75A3F576BCF5248046611CE34B1F8FFC8F302034AFD4AF176EFF67580ED2`; framebuffer log: `393443CE73FE4FB051C44DFFAF1970E2A6EB1C093D16B36B87FDD0450D435BD2`.
- Run 2 GPU log: `1FC9CEB3E85C1150C3E97F18107D6F028822C67E751B476BFA2960255FB8FDAA`; framebuffer log: `7BAE9A5205C1D482AB1B4290D431AC4002E220987235E69DBFB0950B54725E6A`.

## NOT PROVEN

- Shader execution or GPU-computed pixel output.
- 3D rendering or GPU acceleration in a userspace graphics stack.
- Mesa, Freedreno userspace, Turnip, or Vulkan.
- Wayland, Gamescope, Steam, or Proton.
- Long-term GPU stability or N5C Arch/systemd graphics integration.
- A separate SCM success return for Polaris ZAP.

## Retained technical debt

- Early provider-registration CCF/orphan-reparent warning and 1 GHz PLL `-110` remain without root-cause cleanup, despite later formal display power-on PLL success.
- fbcon emitted `sys_imageblit` and `sys_fillrect` “framebuffer is not in virtual address space” warnings.
- GMU supplier `sync_state() pending` remains; CP_NOP/fence success does not prove complete power-management behavior.

## Recommended next stage (not executed)

Mesa/Freedreno offscreen rendering with pixel-result verification: require evidence that the GPU executes real graphics/compute work and produces verifiable output. Then consider render-to-screen, Turnip/Vulkan, Wayland/Gamescope, and later N5C Arch/systemd integration. No such work is part of this handoff.

## Safety accounting

B4 RAM boot = 1; B5 = 1; B6 = 2; total = 4. Flash = 0; erase = 0; format = 0; EDL = 0; GPT modification = 0; bootloader lock-state modification = 0; active internal block-device mount/read/write experiment = 0; intentional persistent device write = 0. Firmware and test binaries were in initramfs RAM; the bars were written to framebuffer RAM. This does not assert that the kernel never enumerated UFS.

N5C remains `N5C COMPLETE — REPRODUCIBLE MINIMAL SYSTEMD BASELINE`. B5/B6 are not promoted to replace or modify that authoritative baseline.
