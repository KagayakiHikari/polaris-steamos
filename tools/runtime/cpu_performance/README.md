# Polaris CPU sustained-throughput candidate

The benchmark and analyzer have bounded device evidence from N26 and N29; they do not themselves set governors or frequencies. The separate **run-case.sh** runner owns temporary policy caps, safety checks, and restoration. A completed measurement is not a validated performance mode. Keep guard values and archive handling under their own review.

Ordinary tests default to the original kernel thermal policy, per the user's 2026-11-01 instruction. The CPU-cap benchmark still applies the explicitly requested per-case caps/worker layout; it does not change governors or thermal trips. `CPU_BENCH_THERMAL_POLICY=kernel` is the default and adds no 50°C SoC stopline. `CPU_BENCH_THERMAL_POLICY=low-temperature` opts into the historical 50°C experiment only when specifically requested. Battery, sensor, memory and cold-start checks remain. Each new case records `thermal-policy`; the analyzer honors it. Cases without that file retain historical low-temperature interpretation, so old results are not reclassified.

Successful analyses with a recorded policy use schema `n25-cpu-sustain-analysis-v2`; kernel mode reports a null extra SoC stopline and null stopline-crossing result (not applicable). Historical untagged cases keep schema v1 and their old stopline. A preferred-temperature score is analysis only and never installs a control policy.

## Benchmark interface

**cpu-throughput <seconds> <cpu-list>** accepts 1–900 seconds and exactly four or eight unique CPU IDs. The four-thread forms are **0,1,2,3** or **4,5,6,7**; the eight-thread form is **0,1,2,3,4,5,6,7**. Each worker is pinned to one CPU before a synchronized start; an affinity failure aborts before the timed work begins. The phone runner restricts accepted layouts more tightly than this binary.

Each work unit runs 64 dependent 64-bit integer-mix rounds. A per-worker checksum is emitted every second so the calculation remains observable after optimization. Standard output is CSV, with metadata and completion markers as comment lines:

~~~text
#META mode=dual8 requested_seconds=300 workers=8 cpus=0,1,2,3,4,5,6,7 units=64_round_mix_blocks
elapsed_s,interval_s,worker_index,cpu,work_units,checksum_hex
...
#DONE status=complete elapsed_ms=300000 rows=2400
~~~

An interrupted run emits **status=interrupted** and exits nonzero; it cannot be mistaken for a completed measurement.

## Analyzer input and results

**analyze_case.py CASE_DIRECTORY** consumes the runner's **throughput.csv**, **telemetry.log**, **caps.before**, **case.rc**, and **restore.rc**. It supports the current logger records:

~~~text
thermal,<zone-type>,<millidegrees-c>
cooling,<cooling-device-type>,<state>
sample,<uptime-seconds>,<battery-temp-tenths-c>,<capacity-pct>,<voltage-uV>,<current-uA>,<max-zone-millidegrees-c>,<policy0-current-kHz>,<policy4-current-kHz>
~~~

The first sample is the runner's unloaded cold sample; the analyzer drops it. Throughput is checked independently in each one-second benchmark bucket. Thermal, battery, cooling, and frequency values are evaluated at their recorded monotonic uptime timestamps; the analyzer never fabricates temperature points or assumes one telemetry record per throughput bucket. Existing logs do not include a separate benchmark-start timestamp, so telemetry alignment is approximate: the first loaded telemetry point defines elapsed 0. The trace must begin/end within 2 seconds of the requested window and have no interval over 3 seconds. All recorded thermal and battery points are checked against the stop lines. Missing throughput rows, nonzero case/restore status, a thermal zone at or above 50 °C, or battery temperature at or above 40 °C produces HOLD. The 48 °C sustained target is separately reported so a measurement may be below the hard stop but miss the preferred thermal target.

The second-half window reports mean throughput, throughput coefficient of variation, max-temperature slope, mean actual frequency, and the fraction of actual telemetry samples below 90% of the requested cap. Late thermal/frequency summaries use only real samples whose timestamps are at or after half the requested duration; slope uses their actual timestamps. These summaries are approximate relative to benchmark start because the current logger schema lacks an explicit start marker. The below-cap field is an observed frequency-to-cap ratio; it does not attribute a frequency drop to thermal throttling. **measurement_steady_state_candidate** uses a provisional rule: at least 30 late throughput seconds, throughput CV ≤10%, and absolute temperature slope ≤0.5 °C/min. It is a measurement criterion, not a product acceptance or “best mode” label.

## Test sequence and limits

First inventory both cpufreq policies read-only. Use the full advertised **scaling_available_frequencies** lists, **related_cpus**, and current limits; never interpolate points. The fresh R1 rescue preflight recorded these tables:

- policy0 / CPUs 0–3: 300000, 403200, 480000, 576000, 652800, 748800, 825600, 902400, 979200, 1056000, 1132800, 1228800, 1324800, 1420800, 1516800, 1612800, 1689600, 1766400 kHz.
- policy4 / CPUs 4–7: 825600, 902400, 979200, 1056000, 1209600, 1286400, 1363200, 1459200, 1536000, 1612800, 1689600, 1766400, 1843200, 1920000, 1996800, 2092800, 2169600, 2246400, 2323200, 2400000, 2476800, 2553600, 2649600 kHz.

Those are the observed frequency tables for that boot, not a promise that every point remains usable in another boot. Each run profile must select only values present in a fresh inventory. The complete cross-product has 414 pairs; do not run that blindly. Root owns the reviewed screening matrix and case order.

Use 5-minute bounded screening cases for each reviewed pair, then 15 minutes for a short-listed candidate. A 15-minute case can expose short-run heating or throughput decay; it does not establish long-term reliability or select a universal best mode. Repeatability across boots, ambient temperatures, battery states, and software sessions remains separate evidence. The previous 1132800/1209600 kHz cap pair reached a 57.5 °C peak and is not a pass baseline. The latest policy stops at 50 °C for thermal zones and 40 °C for the battery, starts only from the reviewed <=45 °C all-zone / <=39 °C battery gate, and reports <=48 °C as the preferred sustained target.

Load testing requires accepted fuel-gauge telemetry in the same boot and the root-owned safety runner's preflight. A boot without trusted battery temperature, capacity, voltage, and current telemetry is ineligible. No charging controls, thermal-trip writes, minimum-frequency writes, boost changes, or policy persistence belong in this benchmark. The analyzer cannot establish power-source truth or safety by itself.

## Host verification

**tests/test_cpu_int_bench.sh** compiles and runs a 3-second pinned host smoke, verifies complete time buckets and rejects bad arguments. **python -m unittest discover -s tools/runtime/cpu_performance/tests -v** tests the analyzer's valid result, hard thermal gate, missing sample, restore status, downclock ratio, temperature drift, realistic irregular telemetry cadence, and long telemetry gaps. These host tests validate software behavior only; they do not qualify the phone.

The staged ARM64 static binary is **artifacts/N26-CPU-PERFORMANCE-HARNESS-R1-20261006/cpu-throughput-aarch64**; its SHA-256 is recorded beside the artifact. Rebuild with:

~~~sh
aarch64-linux-gnu-gcc -static -O2 -std=c11 -Wall -Wextra -Werror -pthread \
  tools/runtime/cpu_performance/cpu_int_bench.c \
  -o artifacts/N26-CPU-PERFORMANCE-HARNESS-R1-20261006/cpu-throughput-aarch64
~~~

## N29 startup sampling revision (2026-10-07)

The runner now checks all-zone startup temperature and battery temperature with a lightweight gate, lowers only reviewed legal maximum frequencies, then performs the full cold telemetry check before starting any work. This reduces the dependence of startup telemetry collection on the restored default caps; it does not prove that sampling was the root cause of a rejected cold gate. All full battery, voltage, capacity, memory, thermal inventory and ownership-aware rollback checks remain. `startup-gate.log` is separate so the existing strict telemetry parser remains unchanged. Both startup gates must pass; the hard limits are unchanged at 45/39°C start and 50/40°C stop. N29 scripts, tests, rejected starts, and results are preserved in `artifacts/N29-CPU-SUSTAINED-R1-20261007`.

The current runner is a Polaris experiment adapter: fixed policy IDs, CPU layouts and 23-zone inventory are device-specific. For another board, resolve policies by `related_cpus`, review its advertised OPPs and inventory, and provide its own board profile and acceptance evidence. Do not copy the Polaris frequencies or numeric inventory requirement as universal values.
