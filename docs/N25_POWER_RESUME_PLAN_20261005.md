# N25 item 6 — power and full-session resume acceptance plan

Date: 2026-10-05. Host-only plan and capture candidate; no phone, serial, fastboot, or NFS action was performed. Full-session suspend/resume is **NOT RUN / NOT PASS**.

## Evidence boundary

- N20 proved a single RTC alarm wake from `s2idle` in a BusyBox RAM-root boot, twice under different boots/configurations. The N20 `suspend-once.sh` has an exact boot-ID/rootfs gate and checks alarm, wakeup-count handshake, IRQ, suspend stats, RTC counter, dmesg and block counters. Its accepted first execution was on boot `00000000-0000-4000-8000-000000000022`, using `rtc-pm8xxx.ko` SHA256 `2eec8a7d9e9364230f8bf46be95ab42eb3cd077c633785af1f52ecef502bb0d7`; module ABI review matched that frozen kernel. This proves the RAM-root/RTC/s2idle slice only.
- N21 proved CPU thermal QoS synthetic feedback and a RAM Arch/systemd thermal-policy path on boot `00000000-0000-4000-8000-00000000000d`. It did not exercise suspend or thermal-policy restoration after resume. Critical trip was 110°C and unchanged in that scoped experiment.
- N24 proved a FEX Vulkan client in direct-DRM Gamescope, normal exit and visible fbcon recovery (R4 on boot `00000000-0000-4000-8000-00000000000e`). It explicitly did not test suspend graphics recovery or input.
- N11 has separate resumed BlueZ/controller and keyboard-viewer evidence. It does not prove Bluetooth and a live graphical application recover together after system suspend; keyboard-viewer evidence is not permission to log raw key events.
- The current device state supplied for this task is a fresh pure-RAM rescue boot `00000000-0000-4000-8000-000000000011`, charger source software (`CHGR_CFG2=03`) and command disabled (`CMD=00`); N25 safe-charger/automatic policy remains unverified. Do not assume reboot restores the charger source or enables charging. The N20 RTC module hash above is not enough to authorize insertion into a different kernel: release, vermagic, imports/ABI, and exact artifact review must match the next selected boot.

## Preconditions and stop gates

1. A fresh RAM boot into the reviewed Arch ARM64/systemd environment is required, with its active boot ID recorded. The present rescue boot is not a full user session, and the charger has no reviewed restoration contract. Keep the charger policy unchanged through the suspend experiment; establish a safe power state and recovery route before arming. If this cannot be established, stop before arming.
2. Review the exact kernel/image, DT, initramfs, RTC module (if needed), session resume harness, and all hashes as one artifact set. Confirm root is Arch (not `rootfs` rescue and not NFS), `/run` is tmpfs, `/sys/power/mem_sleep` selects `s2idle`, RTC wake is enabled, and a short RTC alarm-only test has already passed on this exact boot before any full-session request.
3. Complete a real-load thermal baseline and recovery check on this boot: temperatures, all critical trip values and thermal policy state captured; confirm no critical trip edits and a safe ambient/cool device. The session suspend test must not add thermal emulation, stress, or charger changes.
4. Start the actual N24 direct-DRM Gamescope/FEX client in the intended Arch session. Pair/connect the chosen Bluetooth controller first, and verify it is currently usable. Leave the app and session running. User visually records the display before sleep; after wake, visually confirms the same session/app is present and responsive. Exercise one benign, pre-agreed controller action. Do not capture `/dev/input/event*`, keycodes, typed text, passwords, or authentication prompts.
5. Use a physically available RTC wake and human recovery path. USB serial/ADB may disconnect during suspend; do not treat transport loss as proof of failure or send recovery commands while asleep. No fastboot/flash is part of this test.

## Candidate harness

`tools/runtime/power_acceptance/capture-session-resume.sh` is a reviewed-candidate starting point, not an approved-to-run artifact and was not executed. It requires root, `--arm <current boot ID>`, the s2idle and RTC preconditions, and a `/run/n25-session-ready` marker after the session and recovery path are established. It rejects an existing RTC alarm and checks the expected RTC IRQ label and suspend-stat files before arming. It creates only a private capture directory in `/run`, records one pre-state, sets one +60-second RTC alarm, performs one suspend request, and records one post-state. Its exit cleanup clears only an alarm matching the test's +60-second window. It captures boot ID, uptime, RTC/suspend counters and IRQ, DRM connector status, thermal zone/trip values, power-supply status and per-supply charge policy, USB power/wakeup state, disk counters, process names only, and a count of connected Bluetooth devices. It never reads keyboard event data or dumps Bluetooth addresses/device names. Captured dmesg redacts serial/IMEI/MEID/CPU-ID labels. It stops on mismatched boot ID, failed suspend counters/IRQ, changed charge policy/supply state, or changed thermal critical trip state. A script-level pass would still mean **software gates only**; human display, input, Bluetooth and same-session application recovery evidence is mandatory.

Before any use, resolve candidate limitations in artifact review: validate bash/coreutils availability, confirm exact RTC IRQ label on the selected image, ensure `thermal_critical` serialization is stable, confirm power-supply attribute availability, and add a reviewed archive/export path that does not write internal storage. If a precondition or capture fails, preserve logs, do not retry in the same boot, and diagnose the first failed gate. Do not port the BusyBox N20 harness by assumption.

## Acceptance matrix

| Stage | Evidence to capture | Pass condition | Current status |
|---|---|---|---|
| Fresh baseline | boot ID, root mount, kernel release, RAM `/run`, exact artifact hashes | Reviewed Arch session and known charger state, recoverable by human | Required |
| RTC only | awake alarm IRQ/counter, then one RTC wake; suspend stats, IRQ, dmesg | Alarm delivered; same boot returns; success +1, fail unchanged; no first-failure kernel error | N20 RAM-root slice passed; exact next boot pending |
| Full session before | Gamescope/FEX app visibly running; connected controller works; screen/DRM active; charger policy, supplies, temperatures and critical trip values | All selected components demonstrably active together | Not established |
| One s2idle | one +60s RTC alarm, wakeup_count handshake, one suspend write | Same boot resumes; RTC IRQ advances; success +1/fail unchanged; no retry | Not run |
| Full session after | same process/session, DRM connector/display visually restored, benign controller action works, Bluetooth reconnect/connection verified | User confirms display; input/controller and Bluetooth work; client remains responsive | Not run |
| Policy/thermal restoration | before/after charge_behaviour, ONLINE/status/current/voltage; thermal policy config/runtime thresholds; every critical trip | Charger mode/command unchanged and safe; policy service active and thresholds unchanged; critical trips unchanged | Not run; safe-charger policy remains unverified |
| Storage/kernel health | dmesg before/after, suspend stats, per-device block stats | No new panic/Oops/BUG/call trace; no unexpected UFS writes; failures retained | Not run |

Full-session acceptance requires every row on the **same boot and same user session**. It must be reported as scoped to the observed session and wake path. No evidence here establishes deep suspend, measured sleep power, long-duration battery behavior, arbitrary repeated cycles, or production charger safety.

## Human run sequence after prerequisites clear

1. From a fresh human-initiated RAM boot, verify the charger status/source in read-only form and document the actual recovery plan for the current software-source/disabled-command state. Do not restore charger writes as part of the suspend test.
2. Run the RTC-only stage using the exact reviewed module/harness for this kernel. Confirm the display and physical recovery route before proceeding.
3. Start Gamescope/FEX and connect the controller in Arch. Human verifies visible output and controller response. Capture baseline with the reviewed harness; manually compare charger policy and thermal configuration against the saved baseline.
4. Arm once with the exact boot ID and ready marker. Wait for the RTC wake; let the human inspect the display, controller and Bluetooth behavior. Do not automatically retry after any failure.
5. Export the `/run` evidence to the host through a reviewed, bounded transfer, validate the archive and hashes, review all gates, then append results to the N25 execution log. Until these steps happen, item 6 remains incomplete.
