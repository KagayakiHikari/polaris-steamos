# N6 DISPCC supplier-gating fix — B3 handoff

Date: 2026-09-26  
Status: **N6 DISPCC SUPPLIER-GATING FIX — REPRODUCED IN TWO RAM-ONLY BOOTS**  
Branch relation: parallel N6 display diagnostics; **not** an N5C kernel, image, or runtime promotion.

## Accepted finding: N6-B2 live

The DISPCC platform device was present at about 0.081 s, its built-in driver registered at about 0.140 s, and its first probe occurred at about 0.140 s. The early failure was not caused by a late DISPCC device or late driver registration. The recorded supplier was `88e8000.phy`, compatible `qcom,sdm845-qmp-usb3-dp-phy`; it was unbound, `can_match=0`, and the supplier gate returned `-EPROBE_DEFER`. Near 10.725 s the inferred device link was relaxed; the gate returned 0 and DISPCC/GDSC/provider registration proceeded.

The mechanism `deferred_probe_timeout_work_func() → fw_devlink_drivers_done() → fw_devlink_no_driver() → fw_devlink_relax_link()` is **SUPPORTED BY SOURCE + RUNTIME EVIDENCE**. It was not captured as a dynamic call stack. B2 primary run evidence: `artifacts/N6-B2-LIVE-20260926-183403/` (`bounded-diagnostic.txt`, `runtime-state.txt`, `preflight.txt`, `fastboot-boot.txt`).

Timing comparison: B2 DISPCC provider-ready was approximately 10.730766 s and MDSS probe entry 10.732020 s; the B2 supplier gate first returned 0 at about 10.725 s. These are boot-relative observations, not wall-clock timestamps.

## B3 variable and artifact

The one logical engineering variable was **QMP Combo PHY early availability**. The required Kconfig closure was:

- `CONFIG_PHY_QCOM_QMP_COMBO: m → y`
- `CONFIG_TYPEC: m → y`
- `CONFIG_DRM_AUX_BRIDGE: m → y`

These are dependency-closure changes for one logical variable, not three independent display fixes.

Artifact root: `artifacts/N6-B3-QMP-COMBO-BUILTIN/`  
Image: `boot-n6b3-qmp-combo-builtin.img`  
Size: 13,971,456 bytes  
Image SHA-256: `79366b8c25501b583cdff0dd98233b3735a1a9cb1e021aec023a8525db5dd4a8`  
Config SHA-256: `26dc4e197b1a5c6939310d4a04988664dfb97049557d19a9e0eda2852434dd27`  
Source-diff SHA-256: `318da1e3a2fee2cc66a83f26ec4d00670e26b75ebabad3a824ef6a0a003c10e1` (same source diff hash as B2). The B3 DTB and rescue ramdisk are byte-identical to B2. See `acceptance.json`, `SHA256SUMS`, and `artifact-review.txt` in the artifact root.

## Two live reproductions

| Observation | B3 run 1 | B3 run 2 |
| --- | ---: | ---: |
| QMP Combo PHY match/bind | can_match=1 at ~0.141 s; bound by ~0.296 s | bound by ~0.311 s |
| DISPCC provider ready | 0.298388 s | 0.312980 s |
| `msm_mdss` probe entered | 0.316446 s | 0.331608 s |
| DSI PLL lock | failed, status `0` | failed, status `0` |
| DRM nodes | `/dev/dri/card0`, `/dev/dri/renderD128` | same nodes present |
| DSI connector | `card0-DSI-1`, connected, 1080×2160 | connected, 1080×2160 |
| A630 SQE firmware | `qcom/a630_sqe.fw`, request `-ENOENT` | same failure |
| JDI panel DCS init | `-22` after PLL failure | same failure |

Relative to B2, B3 moved provider-ready from about 10.730766 s to 0.298388 s / 0.312980 s, and MDSS probe entry from about 10.732020 s to 0.316446 s / 0.331608 s. The same supplier availability change reproduced in both boots; the remaining failures persisted.

Run 1 evidence: `artifacts/N6-B3-LIVE-20260926-184648/` (`bounded-diagnostic.txt`, `pll-stack.txt`, `preflight.txt`, `fastboot-boot.txt`); bounded diagnostic SHA-256 `F9901C1CB1C25D52387D0FA8D03C2753D06E774BAF3C699ADD2696EC44C4C725`.

Run 2 evidence: `artifacts/N6-B3-REPEAT-20260926-184837/` (`bounded-diagnostic.txt`, `preflight.txt`, `fastboot-boot.txt`); bounded diagnostic SHA-256 `0C96BE979C1EA8E1C79B24A541A76E79EC23C94459CA3228270AB9FB1AFB86EF`.

The old N6-A observation of `/dev/dri` absent remains valid for that run. B2/B3 later observed DRM nodes on successful MDSS paths, so “`/dev/dri` is always absent” is superseded. Connector `connected` does not establish illumination or scanout.

## Remaining diagnostic boundaries

- **DSI/CCF:** next diagnostic focus is DSI PLL/provider registration and CCF orphan reparent timing. Limited stack evidence includes `__clk_set_parent_after → clk_core_reparent_orphans_nolock → of_clk_add_hw_provider → dsi_phy_driver_probe`. This does not prove CCF orphan reparenting is the root cause. Needed observations include orphan clock identity, intended/current parent, prepare/enable counts, `clk_core_prepare_enable()` return, VCO prepare rate / `pll_on`, and host `power_on` state plus panel transfer return.
- **Panel:** JDI DCS initialization `-22` followed the PLL failure; it may be downstream and is not independently localized.
- **GPU firmware:** `qcom/a630_sqe.fw` request `-ENOENT`; `a630_zap.mbn` path still requires independent validation. Treat firmware work as a separate diagnostic branch.

## Explicitly NOT PROVEN

- Physical screen illumination or actual scanout.
- GPU command submission or accelerated rendering.
- Mesa/Freedreno, Turnip/Vulkan, Wayland, Gamescope, Steam, or Proton operation.
- Long-duration B3 stability.
- Integration of B3 into the N5C Arch/systemd runtime.

## Safety and history

For this accepted N6-B2/B3 handoff: B2 RAM boot = 1; B3 RAM boots = 2; total = 3. Flash = 0; erase = 0; format = 0; EDL = 0; GPT modification = 0; intentional persistent device write = 0. No active UFS block-device mount/read/write experiment was performed. This does not assert that the kernel never enumerated UFS.

Historical N6-A, N6-A2, N6-B1, N6-B2A, N6-B2 and the original takeover handoff remain preserved. The prior Fastboot-blocked B2 attempt is an earlier attempt record; it is superseded as the final B2 status by the later accepted live capture, not erased or rewritten.

N5C remains `N5C COMPLETE — REPRODUCIBLE MINIMAL SYSTEMD BASELINE`. B3 is a separate diagnostic artifact and has not been promoted into that baseline.
