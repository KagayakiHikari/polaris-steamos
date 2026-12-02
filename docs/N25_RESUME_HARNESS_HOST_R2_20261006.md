# N25 Resume Harness Host R2 — 2026-10-06

Scope: host-only hardening of the N25 one-shot capture candidate. No target access, device command, artifact build, or hardware operation occurred. Existing N25 plan and N20/N21/N24 evidence were not rewritten.

## Changes

- `tools/runtime/power_acceptance/capture-session-resume.sh` now arms only when `/` is `tmpfs`, `/etc/os-release` identifies `arch` or `archarm`, PID 1 is `systemd`, and `/run` is tmpfs. The RTC no-alarm read accepts empty or numeric `0`; any other value is preserved and causes HOLD.
- Required suspend/RTC/thermal/power-supply/DRM/dmesg reads fail closed. Thermal trip type and temperature files are required. Power-supply attribute absence and charger-policy unavailability are recorded explicitly; an existing but unreadable attribute stops capture.
- Removed input device name, PHYS, and uevent capture. The harness does not open input event nodes or collect key values, typed text, or credentials.
- Added `validate_session_capture.py`, a mandatory post-capture gate. It checks same boot ID, suspend success +1, fail counter zero and unchanged, RTC epoch advance, RTC IRQ increase, all six `sda`–`sdf` UFS operation/sector/flush counters unchanged, no new kernel panic/Oops/BUG/call-trace fatal lines, unchanged thermal zone type/trip set, and stable captured supply online/status/policy values and attribute availability.
- Diskstats fields intentionally excluded from UFS equality are the cumulative time fields and the instantaneous in-flight I/O field: indexes 3, 7, 9, 10, 14, 16 (time) and 8 (in-flight), counted after the device name. The verifier still requires all cumulative read/write/merge/sector/discard/flush request counters unchanged.
- Added 13 standard-library host fixtures for a passing software capture and failures for changed boot, suspend counters, RTC IRQ, missing UFS devices/evidence, changed UFS counter, new kernel fatal, changed thermal trip, changed/missing power-supply evidence, and nonzero suspend-failure counter.

The existing `/run/n25-session-ready` marker remains only a human-attestation reminder. It is not proof that the session, controller, display, prior RTC-only test, or recovery path was reviewed. A signed human readiness record tied to the exact boot ID is still required before any target use. Physical screen restoration, controller/input response, Bluetooth behavior, and application responsiveness remain human acceptance gates. A software validator PASS cannot claim those results.

## Host checks

- `bash -n tools/runtime/power_acceptance/capture-session-resume.sh`: PASS.
- `python tools/runtime/power_acceptance/test_session_capture_validator.py -v`: 13/13 PASS.
- Python compile of validator and fixture: PASS.
- No device/runtime execution was performed; this remains an unapproved candidate until selected-kernel artifact and precondition review.

## Frozen candidate and hashes

The exact pre-edit candidate is retained as `artifacts/N25-RESUME-HARNESS-HOST-R2-20261006/capture-session-resume.sh.original`, SHA256 `BDDD54EEFC69AD13832D92ACEBE390AE17C1018998DC0FCBC8A0965CAE327979`.

- Updated harness: SHA256 `414FF5CDCB87B89C791684B62C3EBE461509EC5E0B31C5846563610B9A63D8AF`.
- Validator: SHA256 `12405CBC76B2A105EC5DC0161E8CF8B5D90FE0B8EF543E61B4D0BF5AD9AB3C99`.
- Fixtures: SHA256 `73E9A72AABA04E025AC8FE88B411D01162C13FA81D93D34EEB4518E746234A05`.

R2 archive contains the frozen original plus copies of the updated harness, validator, and fixtures. The full-session route remains HOLD as in `N25_FULLSESSION_READINESS_20261005.md`; this change makes the candidate safer to review, not ready to arm.


## Root-cap follow-up — preliminary host-only budget

Main thread has since supplied a read-only target inventory and root package measurements: the current rescue observation reported `MemAvailable=5,568,860 kB`; the proposed compressed full-root transfer object is 832,697,261 B and the expanded tree uses 2,207,621,120 B allocated (2,113,226,735 B apparent). With the 118,415,360 B N24 support payload and a 1 GiB reserve, the conservative all-resident arithmetic leaves about 1,471,061,075 B (~1.37 GiB) beyond those listed items. This is preliminary headroom only: it is from one rescue snapshot, and excludes variation during transfer, extraction, page tables/cache, running services, and display/graphics allocations. It needs a bounded package/hash/manifest and a measured post-stage memory snapshot before it can be called safe.

The local-root boot candidate is a 14,512,128 B image with a 2,350,150 B compressed ramdisk, so it fits the 47 MiB initramfs cap. Its handoff change only accepts a read-only tmpfs mounted at `/archroot`; `n4b_check_arch_mount()` does not enforce a `size=` limit. The candidate also contains no root payload or transfer implementation, and the existing transfer helper is capped at 32 MiB. Thus the arithmetic makes RAM staging plausible but the route remains unready until the exact package, transfer bound, hard tmpfs cap, and post-copy reserve are reviewed. Keep the root mount read-only and preserve the connected-phone constraint; no charging-current increase is part of this route.

I attempted to rerun the frozen root mount fixture under the current Windows host, but its Python harness invokes `sh` and this environment has no `sh.exe`; the run stopped before any fixture case. The committed `HOST_MOUNT_FIXTURES.json` and static `REVIEW_STAGE.md` remain the available prior evidence. This is an environment limitation, not a device or mount-gate result.
