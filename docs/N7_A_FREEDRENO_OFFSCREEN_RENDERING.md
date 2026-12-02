# N7-A — Mesa/Freedreno offscreen GPU rendering

Updated: 2026-09-27. **N7-A-R1 PASS — Freedreno/A630 offscreen hardware rendering and GPU-generated pixel readback verified on the target.** This branch does not promote or replace the N5C baseline.

## Result this turn

- Staged official Arch Linux ARM Mesa `1:26.2.3-1` (`aarch64`, `extra`) and its 18-package archive closure in an isolated WSL-native tree. The package archives are preserved under `artifacts/N7-A-FREEDRENO-OFFSCREEN/mesa-package-archives/`; each archive's repository filename, URL, size, and hash is in `package-archive-manifest.json`. TLS verification was enabled; GPG package signatures were not verified.
- The extracted layer is `/home/project-user/mix2s-steamos-build/staging/n7a-mesa-runtime-r1/runtime`; the N5C rootfs was not modified. A recursive ELF audit found 105/105 AArch64 ELF files, 186 resolving symlinks, and a complete 43-object dependency walk for the EGL/GLES renderer path against the layer plus the N5C rootfs. Two unrelated optional package utilities lack their own non-render dependencies (`sensord`/`librrd.so.8`, `modetest`/`libcairo.so.2`).
- Package inspection identifies the Mesa DRI alias `msm_dri.so → libdril_dri.so`, GLVND's Mesa EGL vendor JSON, and a Gallium library containing `freedreno`/`FD630` identifiers. This is static package evidence only. The archive set has no Turnip shared driver or Vulkan ICD JSON; Vulkan remains unproven and out of scope.
- Built the isolated RAM-only candidate `artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img` from the exact B6 kernel payload and B6 firmware plus N4B network/root-handoff initramfs logic. Only the five ACM/RNDIS gadget modules were replaced with B6-configured modules; B6 GPU firmware/provenance entries were added. Image size is 14,508,032 bytes; SHA-256 is `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`.
- Module vermagic matches `7.1.0-rc1-sdm845-g85f1df2a4ec7`; an independent B6-vmlinux/module export audit found zero unresolved symbols. The B6 source snapshot lacks `.git` metadata, so its source commit is not verified. Kbuild transiently wrote generated files in the source subtree due a relative `M=` invocation; the selected modules were copied to staging and all 180 task-generated Kbuild products were removed. No source text was edited.
- Boot image unpack review confirms embedded payloads. Compared with the frozen N4B image, only kernel size and ramdisk size differ in the boot header. Candidate is within the 16 MiB bound already tested for this device's RAM-only path; this is an offline review, not a device acceptance.

## Live target result

The reviewed candidate was RAM-booted exactly once (`Sending OKAY`, `Booting OKAY`, exit 0). The phone entered D001 rescue on kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`, then one D004 RNDIS transition was used. Windows observed D004 parent, ACM/COM16, and RNDIS MI_00 with `ProblemCode=0`; the phone at `192.168.7.2/24` was reachable through the Windows RNDIS adapter at `192.168.7.1/24`.

One read-only NFSv4.1/TCP root mount and one fixed-token PID1 handoff produced an Arch Linux ARM `/bin/sh -i` PID1 on the RO NFS root. The isolated runtime was exposed through a temporary RO nested NFS export at `/mnt`. A separate explicit mount attempt to `/run/n7a-mesa` failed with the kernel message `NFS: Server address does not match proto= option`; no retry was made. The runtime was accessible through the nested read-only `/mnt` export instead.

The first Mesa invocation proved Mesa execution but selected `llvmpipe` after Freedreno initialization failed (`fd_pipe_new2` allocation failure; DRM `get_param` returned `-6`), and the harness correctly rejected it with exit 30 before shader/draw validation. Bounded kernel logs identified the missing runtime firmware path after the switch-root. The three exact, hash-verified N6 B6 firmware files were then made visible from the isolated runtime export, and the RAM-only `firmware_class.path` was temporarily pointed at `/mnt/lib/firmware`. Kernel logs confirmed `a630_sqe.fw` and `a630_gmu.bin` loaded from that location. The path was restored to `/lib/firmware`; the temporary firmware copies were hash-checked and removed from Mesa staging after the test.

The final Freedreno-only harness run reported `GL_VENDOR=freedreno`, `GL_RENDERER=FD630`, and `/dev/dri/renderD128`. Vertex/fragment shader compilation and program link passed; the framebuffer was complete; draw GL error was zero; `glFinish` returned; all four `glReadPixels` RGBA samples exactly matched the expected red, green, blue, and yellow values. `PIXEL_VERIFICATION=PASS`; harness exit code 0. This is the accepted N7-A result. The earlier llvmpipe invocation is retained as a rejected diagnostic attempt, not as accepted rendering.

One successful hardware-render invocation was captured after the correction. No second independent reproduction was run. Mesa package signatures remain **NOT VERIFIED**; archive SHA-256 verification is not signature verification. The full serial evidence is in `artifacts/N7-A-FREEDRENO-OFFSCREEN/live-r1-20260927-110622/serial-session.log` (device serial/CPUID fields redacted); concise results are in `gpu-render-summary.txt` and `execution-state.json`.

The temporary Mesa export file was removed and exports reloaded; the local probe mount was unmounted; the host bind mount was detached after a normal unmount reported busy. The original N5C export file retained SHA-256 `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`, and active exports contain only the N5C root. The phone remains running from that RO NFS root, so Windows RNDIS `192.168.7.1/24`, the existing portproxy/firewall, WSL, and NFS server were intentionally left active for continuity. No N5C rootfs content or persistent phone storage was written.

## Harness and acceptance contract

Harness source: `artifacts/N7-A-FREEDRENO-OFFSCREEN/freedreno_offscreen_test.c` (SHA-256 `5e77a63695a5a150f3bf561b393e1fd5c984ca76d761cfa4e3cc71d5e3db9ba1`). Cross-built AArch64 PIE: `freedreno-offscreen-aarch64` (71,584 bytes; SHA-256 `5fc2da462588bda17453316731390f574bdc96243102031d886a47827e1cc227`). It uses surfaceless EGL, GLES2, a 64×64 RGBA texture-backed FBO, GLSL shaders, a fullscreen-triangle draw, `glFinish`, and four quadrant `glReadPixels` samples with tolerance 8. It rejects known software renderer names and requires a DRM render-node fd.

N7-A acceptance on the actual Polaris B6 kernel is met by the captured run:

- Freedreno is loaded and `GL_RENDERER` identifies Adreno 630/Freedreno; llvmpipe/softpipe/swrast/zink are rejected.
- EGL/GL context, shader compile/link, draw, GPU completion and all expected pixel samples pass.
- Loader/render-node evidence excludes software fallback.
- Independent reproduction: **NOT RUN**; the successful run was one invocation in the same RAM boot after a failed software-fallback invocation and the firmware-path correction.

Vulkan, display scanout, Wayland, Gamescope, Steam, Proton and N5C rootfs integration remain outside this task.

## Baseline and safety

`docs/CURRENT_BASELINE.md` was not changed. Frozen B6 image remains 14,589,952 bytes, SHA-256 `847280956d6080f5bfbfe70d0414a101f022e1de813a8621b537de30565db743` (as recorded in accepted B6 artifacts). N5C rootfs content was not modified, B6 image was not modified, and no persistent phone storage was written. Runtime staging received three temporary firmware copies for the live test; their hashes were verified and the copies were removed afterward.

See `artifacts/N7-A-FREEDRENO-OFFSCREEN/acceptance.json`, `offline-validation.json`, `mesa-provenance.json`, `runtime-staging-manifest.json`, `dependency-manifest.json`, and `candidate-r1/` for detailed hashes and review evidence.
