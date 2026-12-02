#!/bin/sh
# One reviewed CPU-cap case. RAM only; never alter minimums, boost or thermal trips.
set -eu
b=${CPU_BENCH_BUSYBOX:-/bin/busybox}
root=${CPU_BENCH_SYSFS:-/sys}
state=${CPU_BENCH_STATE:-/run/n26}
die() { echo "CPU_CASE_HOLD=$*" >&2; exit 1; }
thermal_policy=${CPU_BENCH_THERMAL_POLICY:-kernel}
case "$thermal_policy" in kernel|low-temperature) :;; *) die 'unknown thermal policy';; esac
[ "$#" = 5 ] || die 'usage: cap0 cap4 seconds cpu-list case-name'
cap0=$1 cap4=$2 seconds=$3 cpus=$4 name=$5
for v in "$cap0" "$cap4" "$seconds"; do
  case "$v" in ''|*[!0-9]*) die 'invalid integer';; esac
done
case "$cpus" in 0,1,2,3|4,5,6,7|0,1,2,3,4,5,6,7) :;; *) die 'unsupported affinity';; esac
case "$name" in ''|*[!a-zA-Z0-9_-]*) die 'unsafe name';; esac
[ "$seconds" -ge 10 ] && [ "$seconds" -le 900 ] || die 'duration bounds'
out=$state/cases/$name
[ ! -e "$out" ] || die 'case already exists'
[ -x "$state/cpu-throughput" ] || die 'reviewed benchmark missing'
[ -f "$state/benchmark.sha256" ] || die 'benchmark hash missing'
$b sha256sum -c "$state/benchmark.sha256" || die 'benchmark identity'
$b mkdir -p "$state/cases"
$b mkdir "$state/case.lock" || die 'another case active'
$b mkdir "$out"
printf '%s\n' "$thermal_policy" > "$out/thermal-policy"
worker=
restore_rc=0
cleanup() {
  rc=$?; trap - EXIT HUP INT TERM
  [ -z "$worker" ] || { kill "$worker" 2>/dev/null || true; wait "$worker" 2>/dev/null || true; }
  if [ -f "$out/caps.before" ]; then
    while read -r p old cap; do
      current=$($b cat "$p/scaling_max_freq") || { restore_rc=1; continue; }
      if [ "$current" = "$cap" ]; then
        printf '%s\n' "$old" > "$p/scaling_max_freq" || restore_rc=1
        [ "$($b cat "$p/scaling_max_freq")" = "$old" ] || restore_rc=1
      elif [ "$current" != "$old" ]; then
        echo "OWNERSHIP_CHANGED=$p:$current" >> "$out/restore.log"
        restore_rc=1
      fi
    done < "$out/caps.before"
  fi
  printf '%s\n' "$restore_rc" > "$out/restore.rc"
  [ "$restore_rc" = 0 ] || rc=1
  $b rmdir "$state/case.lock" || rc=1
  printf '%s\n' "$rc" > "$out/case.rc"
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 143' HUP INT TERM
p0=$root/devices/system/cpu/cpufreq/policy0
p4=$root/devices/system/cpu/cpufreq/policy4
for item in "0:$cap0" "4:$cap4"; do
  ix=${item%%:*}; cap=${item#*:}; p=$root/devices/system/cpu/cpufreq/policy$ix
  old=$($b cat "$p/scaling_max_freq")
  min=$($b cat "$p/scaling_min_freq")
  [ "$cap" -ge "$min" ] && [ "$cap" -le "$old" ] || die 'cap outside baseline'
  found=0
  for f in $($b cat "$p/scaling_available_frequencies"); do [ "$cap" != "$f" ] || found=1; done
  [ "$found" = 1 ] || die 'cap not an advertised OPP'
  printf '%s %s %s\n' "$p" "$old" "$cap" >> "$out/caps.before"
done
battery=$root/class/power_supply/qcom-battery
sample() {
  cold=$1
  t=$($b cat "$battery/temp") || die 'battery telemetry missing'
  soc=$($b cat "$battery/capacity") || die 'SOC telemetry missing'
  voltage=$($b cat "$battery/voltage_now") || die 'voltage telemetry missing'
  current=$($b cat "$battery/current_now") || die 'current telemetry missing'
  printf 'battery_raw,%s,%s,%s,%s,%s\n' "$($b cut -d ' ' -f 1 /proc/uptime)" "$t" "$soc" "$voltage" "$current" >> "$out/guard-observations.log"
  for reading in "$t" "$soc" "$voltage"; do
    case "$reading" in ''|*[!0-9]*) die 'invalid battery telemetry';; esac
  done
  [ "$t" -lt 400 ] && [ "$t" -ge 0 ] || die 'battery temperature'
  [ "$soc" -ge 25 ] && [ "$soc" -le 100 ] || die 'SOC outside test bounds'
  [ "$voltage" -ge 3300000 ] && [ "$voltage" -le 4450000 ] || die 'battery voltage'
  [ "$cold" != 1 ] || [ "$t" -le 390 ] || die 'battery not at baseline'
  available=$($b awk '/MemAvailable:/ {print $2}' /proc/meminfo)
  [ "$available" -ge 524288 ] || die 'memory floor'
  max=0 count=0
  for z in "$root"/class/thermal/thermal_zone*; do
    kind=$($b cat "$z/type") || die 'thermal identity missing'
    temp=$($b cat "$z/temp") || die 'thermal reading missing'
    case "$temp" in ''|*[!0-9]*) die 'invalid thermal reading';; esac
    printf 'thermal,%s,%s\n' "$kind" "$temp" >> "$out/telemetry.log"
    if [ "$thermal_policy" = low-temperature ]; then
      [ "$temp" -lt 50000 ] || die "thermal stop line $kind=$temp"
    fi
    [ "$temp" -le "$max" ] || max=$temp
    count=$((count+1))
    printf 'thermal,%s,%s\n' "$kind" "$temp" >> "$out/telemetry.log"
  done
  for c in "$root"/class/thermal/cooling_device*; do
    printf 'cooling,%s,%s\n' "$($b cat "$c/type")" "$($b cat "$c/cur_state")" >> "$out/telemetry.log"
  done
  [ "$count" -ge 23 ] || die 'thermal inventory incomplete'
  [ "$cold" != 1 ] || [ "$max" -le 45000 ] || die 'CPU not at baseline'
  printf 'sample,%s,%s,%s,%s,%s,%s,%s,%s\n' "$($b cut -d ' ' -f 1 /proc/uptime)" "$t" "$soc" "$voltage" "$current" "$max" "$($b cat "$p0/scaling_cur_freq")" "$($b cat "$p4/scaling_cur_freq")" >> "$out/telemetry.log"
}
# Fail closed with a lightweight temperature gate before lowering caps.
# Full telemetry is then sampled under the requested caps, before any workload.
start_t=$($b cat "$battery/temp") || die 'startup battery telemetry missing'
printf 'startup_battery_raw,%s,%s\n' "$($b cut -d ' ' -f 1 /proc/uptime)" "$start_t" >> "$out/startup-gate.log"
case "$start_t" in ''|*[!0-9]*) die 'invalid startup battery telemetry';; esac
[ "$start_t" -ge 0 ] && [ "$start_t" -le 390 ] || die 'battery not at baseline'
start_summary=$($b awk 'BEGIN{m=0;n=0} {if($1 !~ /^[0-9]+$/)exit 1; if($1>m)m=$1;n++} END{print m,n}' "$root"/class/thermal/thermal_zone*/temp) || die 'startup thermal telemetry missing'
printf 'startup_thermal_raw,%s,%s\n' "$($b cut -d ' ' -f 1 /proc/uptime)" "$start_summary" >> "$out/startup-gate.log"
set -- $start_summary
[ "$#" = 2 ] && [ "$2" -ge 23 ] && [ "$1" -le 45000 ] || die 'CPU not at baseline'
printf 'startup_gate,%s,%s,%s\n' "$($b cut -d ' ' -f 1 /proc/uptime)" "$1" "$start_t" >> "$out/startup-gate.log"
while read -r p old cap; do
  printf '%s\n' "$cap" > "$p/scaling_max_freq"
  [ "$($b cat "$p/scaling_max_freq")" = "$cap" ] || die 'cap readback failed'
done < "$out/caps.before"
sample 1
# The benchmark interface is reviewed with the accompanying C source.
"$state/cpu-throughput" "$seconds" "$cpus" > "$out/throughput.csv" 2> "$out/benchmark.stderr" &
worker=$!
n=0
while kill -0 "$worker" 2>/dev/null; do
  sample 0
  n=$((n+1)); [ "$n" -le $((seconds+10)) ] || die 'benchmark deadline'
  $b sleep 1
done
wait "$worker" || die 'benchmark failure'
worker=
echo CPU_CASE_COMPLETED
