# N25 Full-Session Resume Host Readiness — 2026-10-05

Scope: host-only review of `docs/N25_POWER_RESUME_PLAN_20261005.md`, `tools/runtime/power_acceptance/capture-session-resume.sh`, and the minimum N20/N21/N24/rootfs records needed to determine whether a concrete full-session route is ready. No phone, serial, fastboot, NFS service, or target was accessed. No device command was run. Frozen artifacts were not modified.

## Decision

**HOLD — no demonstrated RAM/local-Arch full-session route is ready to arm.** N20 proves a RAM-root RTC/s2idle slice, N21 proves a separate RAM Arch/systemd thermal-policy slice, and N24 proves the direct-DRM FEX graphics slice. They are separate observations and do not establish one boot/session containing local Arch root, graphics, Bluetooth input, temperature policy, safe charger state, and RTC resume.

The exact N24 route is reproducible only as a prior NFS-root session: the R3 report records D001→D004→NFS→Arch→systemd; its payload is five runtime bundles totaling 118,415,360 bytes (payload.tar), and its launcher SHA256 is `8ad9018f7f08ce60e41642510c614c8f248f16df18ad45549826970f381e5eb6`. R4 uses the same 3,380-byte launch.sh logic (SHA256 `ebf3e28e7c68bbdad19f23f0bbaee9dbb8fc3cd9f8af4503e8c38be42a717900`) and archive SHA256 `1f6d47f079ee7a22d09ed09721f599e5d752955ba0c1db8118c2d37d9c57a014`. Both launchers hard-code NFS-session `/run/n22-*`, `/run/n23-*`, and `/run/n24-*` trees. R3 and R4 live evidence both report boot ID `00000000-0000-4000-8000-00000000000e`; they are not independent full-session boots. R4’s physical display and fbcon restoration passed, but the launcher explicitly sets `WLR_LIBINPUT_NO_DEVICES=1`, so it does not establish controller/input use.

The 118 MB figure is **only** the N24 supporting runtime payload, not the Arch root filesystem size. The reviewed files do not provide an exact unpacked/local Arch rootfs size or a ready local-RAM staging package. M1.6G-E’s full-Arch first-member candidate was 556,650,496 bytes (SHA256 `3d546278d93bf330598fc72208cd3846ef7ade3b033d791589ace1eb927cb7bc`) and produced no target USB/rescue observation during 600 seconds. M1.6G-F’s 560,214,016-byte synthetic scale control also produced no observation. These results do not identify the failure cause, but they mean this full-Arch RAM boot route is not demonstrated. The current fresh rescue boot has `rootfs` root; it is not a candidate full session.

No internal rootfs destination is approved. M1.7B recorded an unexplained cust block-counter increment and stopped; userdata still has data/encryption/rollback uncertainty. A local persistent Arch root must not be assumed available. The viable direction for item 6 remains a *new, reviewed RAM-root boot artifact* that stages the Arch environment and N24 runtime locally, or a separately approved storage decision; current records do not establish either as ready.

## Harness review

The script has useful one-shot safeguards: exact boot-ID token, root privilege, `/run` tmpfs, selected `s2idle`, RTC wake source, wakeup-count interface, suspend stats and expected IRQ label checks; it refuses an existing capture directory and requires `/run/n25-session-ready`. It requests one +60 second alarm and one `mem` write, and its EXIT cleanup only clears an alarm in the owned time window. It does not read input event payloads or Bluetooth names/addresses. It is a candidate and should remain unrun until artifact review and preconditions pass.

Resolve these issues before approving it for a selected boot:

1. **RTC unarmed readback assumption:** the precondition requires `wakealarm` to be empty. Linux RTC sysfs commonly represents no alarm as `0`, so this may reject a clear RTC. Confirm the exact target kernel’s readback and accept only its reviewed no-alarm representation (for example empty or `0`), preserving any nonzero alarm.
2. **No Arch/local-root identity gate:** it excludes `rootfs`, `nfs`, and `nfs4`, but accepts any other filesystem. Add a reviewed check for the expected Arch ARM64/systemd environment and a local RAM-backed root/source contract; do not infer this from filesystem type alone.
3. **Evidence is captured but key post-gates are not enforced:** the script saves dmesg and disk counters but does not compare them for new panic/Oops/BUG/call trace or unexpected UFS non-time deltas. Add reviewed comparisons or clearly mark them mandatory manual gates before any PASS classification. It also does not compare ordinary thermal policy thresholds/runtime values, only critical trips; record and compare the selected N21 policy state explicitly.
4. **Precondition ownership is external:** `/run/n25-session-ready` is an empty marker and can be created without the script proving that Gamescope/FEX is active, the controller is currently usable, the human has confirmed the display/recovery path, or the short RTC-only trial passed on this exact boot. Keep those as explicit signed/manual checklist gates tied to the boot ID; do not make the marker alone evidence.
5. **Power policy coverage:** comparison checks `charge_behaviour` plus supply `online/status/charge_behaviour`; it captures current/voltage but correctly cannot require them to remain fixed. Confirm that every relevant charger control attribute on the selected image is included, and record the current software-source / command-disabled charger state before arming. N25 currently says safe charger restoration/automatic policy is unverified, which remains a hard stop.
6. **Export/privacy:** dmesg redaction is a narrow regex; input device names and PHYS strings are also captured. Review the actual output against the project’s data-minimization needs before exporting. Export path is intentionally absent and must be separately reviewed as plan states.

The script does not currently validate shell/coreutils versions, IRQ label, thermal-trip serialization, and power-supply attributes; the plan correctly lists these as selected-image artifact review items. An execution-level software-gate pass still cannot substitute for the human visual, benign controller, Bluetooth, and same-session application checks.

## Concrete next route and gates

Do not arm from boot `00000000-0000-4000-8000-000000000011`: it is rescue `rootfs`, charging source is software with command disabled, and the safe restoration contract is not reviewed. Do not reuse the N20 RTC module solely by hash; the plan itself requires exact target kernel release/vermagic/import ABI review.

A concrete candidate can be made reviewable only after a fresh, artifact-reviewed RAM boot that demonstrates all of the following before any session-resume request: local RAM Arch ARM64/systemd root and `/run` tmpfs; exact active boot ID; validated N24 runtime staging and launcher paths (or a narrowly reviewed local-path adaptation); RTC module/driver ABI and IRQ label matching this kernel; awake alarm then RTC-only s2idle pass on this same boot; safe current charger state/recovery plan without changing it for this test; live thermal baseline/policy; Gamescope/FEX visibly active; paired controller currently working; and physical/human RTC recovery route. Then review this harness’s gaps above and use a single controlled suspend request. A miss at any prerequisite means stop before arming.

## Evidence references

- `docs/N25_POWER_RESUME_PLAN_20261005.md`
- `docs/N25_ITEMS_1_TO_6_ACCEPTANCE_20261005.md`
- `docs/N20_POWER_COMPAT_PROGRESS_20261004.md`
- `docs/N21_THERMAL_SYSTEM_RESULT_20261005.md`
- `docs/N24_FEX_GAMESCOPE_CLOSEOUT_20261005.md`
- `artifacts/N24-FEX-GAMESCOPE-R3-20261005/N24_FEX_GAMESCOPE_R3_REPRODUCTION_20261005.md`
- `logs/m1.6g-e-full-arch-proven-rescue-crossover.log`, `logs/m1.6g-f-arch-scale-synthetic-entropy.log`
- `artifacts/M1.7B/rootfs-destination-matrix.md`, `artifacts/M1.7B-S4A/rootfs-size-scenarios.csv`

## Added execution constraint (parent-provided latest user steering)

Keep the phone physically connected to the computer throughout; no adapter specification is available. Preserve the observed 500 mA SDP limit and known load deficit; do not propose increasing input current as a remedy. The 47 MiB initramfs cap rules out embedding the full Arch root and the 118 MB N24 runtime payload in initramfs. A feasible host-side design to investigate is a small reviewed initramfs that establishes the already-proven USB transport, stages the exact Arch root/runtime payload into RAM `/run` (subject to a measured RAM budget), then pivots into that local RAM root before the session. This is only a design direction, not an existing proven route: target RAM staging capacity, exact Arch unpacked size, USB transfer/resume behavior, and a safe same-cable human recovery path remain unverified. The suspend plan must retain RTC plus physical recovery and must not treat USB/serial continuity as guaranteed during sleep.

## Host harness R2 update — 2026-10-06

`docs/N25_RESUME_HARNESS_HOST_R2_20261006.md` records the host-only hardening and fixture results. The original candidate was preserved before edits in `artifacts/N25-RESUME-HARNESS-HOST-R2-20261006/`. The harness now enforces a local tmpfs Arch/Arch ARM systemd root, handles clear RTC alarm readback as empty or `0`, fails closed on required evidence reads, and runs an independent validator for same-boot resume, suspend counters, RTC IRQ/time, six UFS devices' non-time operation counters, new kernel fatal lines, thermal trips, and power-supply state.

Thirteen host fixtures and static shell/Python checks pass. The marker remains an attestation reminder; a signed human readiness record bound to the boot ID is still required. No device run occurred. This does not resolve the full-session route HOLD or establish visual/input/BT/application recovery.

## Root-cap follow-up — preliminary RAM budget (2026-10-06)

Main thread supplied a read-only inventory with `MemAvailable=5,568,860 kB`, a proposed 832,697,261 B compressed root transfer object, and a root tree allocated size of 2,207,621,120 B. Including N24’s 118,415,360 B support payload and a 1 GiB reserve leaves approximately 1,471,061,075 B (~1.37 GiB) in this one-snapshot arithmetic. This makes RAM staging plausible, not accepted: transfer/extraction overhead and graphics/service memory are not included, and the snapshot can vary.

The local-root R1 image’s 2,350,150 B ramdisk fits the 47 MiB cap, but it only permits a read-only tmpfs at `/archroot`; the handoff code does not enforce a tmpfs `size=` limit and carries no root payload or transfer path. The existing transfer helper’s 32 MiB cap is insufficient. A bounded, hash-verified package plus tmpfs cap and measured post-stage reserve remain open. Full-session route stays HOLD.

## 2026-10-06: Arch RAM-root minimal systemd and awake RTC PASS (scoped)

Boot 00000000-0000-4000-8000-000000000012 retained. Exact owned download tmpfs normally unmounted, root remained3GiB-capped ro tmpfs. PID1 switched to Arch Bash then systemd using N5C-derived masked minimal runtime; tty service and USB network active, NFailedUnits0, no NFS mounts, six UFS read/write/discard deltas0. Available memory~3.2GiB. ARCH_RAM_ROOT_MINIMAL_SYSTEMD_SCOPED_PASS.

One exact-ABI RTC module insertion RC0; rtc0 wakeup enabled. One +10s awake alarm delivered CPU IRQ0->1 and auto-cleared, RTC counter advanced12s. RTC_REGISTRATION_AWAKE_ALARM_SCOPED_PASS. Initial script incorrectly included hardware IRQ identifier in absolute sum; raw before/after lines independently show0->1, future harness parser corrected. RTC probe hctosys reset system clock to1970; relative counter proven, accurate date not proven.

Full-session suspend remains NOT RUN: restore graphics/input on this local-root session, add reviewed battery telemetry and mandatory validation runtime (python3 currently absent), then establish physical recovery readiness before arming. No charging controls/bypass/99% policy enabled. Full evidence and continuation contract: artifacts/N25-LOCAL-SYSTEMD-R1-20261006/RESULT.md. Frozen N5C/N24 baselines untouched.