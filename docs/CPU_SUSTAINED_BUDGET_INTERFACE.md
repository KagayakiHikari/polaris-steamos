# CPU sustained-work budget interface (draft)

Status: design-only contract for a future v2 draft field. No service, daemon, UI, profile, or device implementation is included here.

This note supplements [the v1 CPU performance interface](CPU_PERFORMANCE_CONTROL_INTERFACE.md). It does not change the sealed N29 R1 report or `boards/polaris/cpu-performance-interface.json`. The existing v1 profile remains `enabled: false`, `selected_mode: kernel`, and `validated_modes: []`; v1 `Get`/`SelectMode` must continue to reject unvalidated performance modes.

## Meaning of a CPU work budget

The proposed v2 draft field is `cpu_budget_percent`. It describes an aggregate CPU scheduling budget for a cgroup, separate from per-cluster `little_max_khz` and `big_max_khz` frequency ceilings:

- `CPUQuota=800%` means up to eight CPU-equivalents of runtime on average, subject to the CPU set available to the cgroup. On an eight-CPU allowed set, it places no aggregate quota restriction below that set's full capacity.
- `CPUQuota=600%` allows up to six CPU-seconds per wall-clock second on average. It does not offline two CPUs, pin threads, select an affinity mask, or lower a frequency cap. Eight workers may all run at once for part of a quota period and then be throttled; the number is an aggregate budget over the period, not a core-selection instruction.
- A 600% budget does not mean 75% game FPS, 75% CPU frequency, or 75% of any application-level performance metric. Workload scaling, GPU limits, memory, thermals, and scheduler behavior determine application results.

For Polaris CPU-only experiments, the only initially allowed draft value is 600%. This is an experiment setting, not a formal performance mode. Future generic bounds must be derived from the current online CPUs intersected with the service's effective allowed CPU set (`allowed_cpu_count`); do not hardcode an assumed eight CPUs. A value above `100 * allowed_cpu_count` is invalid. This bound does not imply that every in-range value has been measured or approved.

On cgroup v2, the selected service's effective `cpu.max` must correspond to the requested budget and period. For the current experiment, the expected exact readback is `600000 100000` (600 ms quota in a 100 ms period). Before starting any worker, read back and validate the effective control from the actual service cgroup. If the CPU controller is unavailable, the service cannot identify its cgroup, the period is unknown, or the readback does not match, return `CPU_BUDGET_HOLD` and do not start the benchmark. Never continue with an implicit or silent unlimited budget.

## Guard separation and measurement limits

The current 600% experiment puts the eight benchmark workers and the safety monitor in the same unit with a 100 ms quota period. The 600% cap therefore applies to their combined runnable work. A monitor can consume part of the budget or be delayed if the cgroup has already exhausted its quota during the current period. The sampling cadence, actual guard scheduling delay, and stop latency under this arrangement still require review. This experiment does not establish production guard isolation.

A production monitor must run in a separate guard cgroup whose execution budget is not taken from the game or benchmark cgroup. Define and measure that monitor's scheduling reserve and maximum observation/stop latency under CPU contention before calling the boundary production-ready. Keep the guard active until workload shutdown, frequency restoration, and cgroup cleanup have completed. A service timeout or worker exit must not silently remove the only guard before restoration.

CPU quota and frequency caps answer different questions and should be recorded separately in every case manifest: requested and effective budget/period, allowed CPU set, per-cluster requested and actual frequencies, benchmark worker count/affinity, guard placement, thermal/battery samples, return status, and restoration status. The quota alone is not a substitute for frequency-cap evidence or thermal monitoring.

## Draft and mode-selection contract

The proposed future v2 draft may include `cpu_budget_percent`, per-cluster frequency caps, user temperature targets, and an interface visibility setting. `SaveDraft` should validate the budget against `allowed_cpu_count` and save only a RAM draft with a revision. `RunExperiment` must use one bounded case, enforce the experiment guards, read back the cgroup budget before starting the workload, and restore only frequency values it still owns. After all workers exit, the service must verify frequency restoration and remove its empty experiment cgroup; cleanup failure remains a HOLD and must be reported with evidence.

`ModeSelect` requires evidence for both the frequency caps and CPU budget, plus sustained cross-boot validation and graphics/game validation for the intended mode. Missing any part returns `UNVALIDATED_MODE`. A CPU-only benchmark cannot validate a gaming mode. Current v1 `Get`/`SelectMode` behavior stays unchanged until a separately reviewed schema and implementation exist.

RAM-draft UI visibility is a separate setting from CPU protection. It may control whether an entry is shown; hiding the control must not disable, weaken, or hide the thermal/battery guards, stop conditions, or a running experiment. A future v2 interface needs a schema/version identifier and optimistic-concurrency `revision` on draft writes so an older UI cannot overwrite newer settings. The current Quick Settings/Overlay CPU UI and control service are not implemented.

## Portable topology discovery

Discover CPU clusters by reading each current cpufreq policy's `related_cpus`, then map discovered CPUs against online and effective allowed CPU sets. Do not hardcode `policy0` or `policy4`; those are names from the current boot, not stable cluster identities. Resolve each cluster's legal OPPs from that boot and validate frequency caps independently of the quota. If cluster membership, online state, allowed CPU count, or controller state cannot be determined consistently, fail closed with `CPU_TOPOLOGY_HOLD` or `CPU_BUDGET_HOLD` before running work.

## Current experiment boundary

The first 600% quota attempt failed closed in `ExecStartPre` before cooldown or benchmark work. The boot uses cgroup v2 and exposes the `cpu` controller, but its kernel configuration has `CONFIG_CFS_BANDWIDTH` unset and the service cgroup has no `cpu.max`. The strict readback gate therefore exits on a missing file; it does not accept the systemd-requested `CPUQuota=600%` properties as proof of an effective quota. No CPU caps or workers were started by this quota attempt. See the separate [N29 quota kernel-gate handoff](N29_CPU_BUDGET_KERNEL_GATE_20261007.md) and its frozen evidence archive. A CFS-enabled kernel candidate must be built and its effective `cpu.max` verified before any later quota workload is considered.

This result does not change the sealed N29 R1 CPU-frequency screening report or the disabled v1 profile. No quota workload, game, or performance mode has been achieved.

The existing start and stop protections remain unchanged: all required CPU/SoC zones must satisfy the existing cold-start gate and the battery must be at or below 39°C before a case starts; any CPU/SoC zone at 50°C or battery at 40°C stops the case. A draft field, an unavailable controller, or a hidden UI entry cannot raise or disable these protections.
