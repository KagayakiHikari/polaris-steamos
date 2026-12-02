# N9-A — Vulkan Wayland WSI

2026-09-29：**PASS — Turnip/A630 Vulkan cube presented on the physical display via Wayland; finite 6000-frame invocation exited 0.**

User visual confirmation: “能看到旋转的立方体”. One independent RAM boot reused the frozen graphics candidate and authoritative N5C systemd root. Weston FD630/GL compositor, DSI XR24 output and explicit Turnip Vulkan ICD were used. No persistent installation or phone storage write.

The full handoff, exact command, runtime and package hashes, limitations, cleanup and timeline are in [N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md](N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md). The mainline merge and evidence index are N8C_N9A_MAINLINE_MERGE.md（本地归档） and [PROJECT_EVIDENCE_INDEX.md](PROJECT_EVIDENCE_INDEX.md). Acceptance records are under `artifacts/N9-A-VULKAN-WSI/`.

Verified scope: official signed Arch Linux ARM `vulkan-tools 1.4.357.0-1` (package SHA-256 `c251a1c0f6883a4092cbae685923b803a10b44ce4cde6f367f8523d4b1e4bfc3`, signer fingerprint `68B3537F39A313B3E574D06777193F152BDBE6A6`); Turnip Adreno 630, vendor `0x5143`, device `0x6030002`, device API `1.3.354`, Mesa `26.2.3`; explicit Wayland WSI/FIFO; standard Khronos `vkcube`, 6000 frames, natural exit RC=0, and user visual confirmation. Loader 1.4.357 is not evidence of device Vulkan 1.4 support. The runtime delta archive is 3,444,903 bytes, SHA-256 `17fd1f867dc290a52dab3deea1813d9e5ad39b11b1a4aa749ddcfc06c45670ab`; 6 regular files and 31 ELF objects in the audited dependency closure.

The accepted command and exact interpretation are preserved in the handoff. No Vulkan API trace, per-present count/timing, or new pixel readback was collected; the visible cube is visual evidence, not pixel-perfect acceptance. XB4H/modifier warnings do not establish support for those formats/modifiers. No HDR, direct scanout, all-modifier support, or long-term stability is claimed.

Limits: one independent RAM boot, no API trace/per-frame presentation timing, no new pixel readback, no HDR/direct-scanout/modifier-matrix acceptance. XB4H unsupported-format kernel messages are retained. **At this N9-A report's 2026-09-29 cutoff**, Gamescope was offline package/static-dependency preparation only; that timeline statement is superseded by the scoped N9-B result on 2026-09-30. FEX/Box64 and Steam/Proton remain unvalidated.
