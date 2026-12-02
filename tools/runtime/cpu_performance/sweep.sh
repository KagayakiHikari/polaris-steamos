#!/bin/sh
# Initial screening only, not a sustained-performance acceptance.
set -eu
b=/bin/busybox
s=${CPU_BENCH_STATE:-/run/n26}
CPU_BENCH_THERMAL_POLICY=${CPU_BENCH_THERMAL_POLICY:-kernel}
case "$CPU_BENCH_THERMAL_POLICY" in kernel|low-temperature) :;; *) echo UNKNOWN_THERMAL_POLICY >&2; exit 1;; esac
export CPU_BENCH_THERMAL_POLICY
[ "$($b cat /proc/sys/kernel/random/boot_id)" = "$1" ] || exit 1
[ ! -e "$s/sweep.started" ] || exit 1
printf '%s\n' "$1" > "$s/sweep.started"
finish() { rc=$?; trap - EXIT; printf '%s\n' "$rc" > "$s/sweep.rc"; exit "$rc"; }
trap finish EXIT
trap 'exit 143' HUP INT TERM
for cluster in little big; do
  if [ "$cluster" = little ]; then ix=0; cpus=0,1,2,3; else ix=4; cpus=4,5,6,7; fi
  for f in $($b cat /sys/devices/system/cpu/cpufreq/policy$ix/scaling_available_frequencies); do
    [ ! -d /sys/class/net/usb0 ] || { echo USB_BASELINE_CHANGED >> "$s/sweep.log"; exit 1; }
    # Return to a matched warm idle baseline before each independent case.
    waits=0
    while :; do
      t=$($b cat /sys/class/power_supply/qcom-battery/temp)
      max=$($b awk 'BEGIN{m=0} {if($1>m)m=$1} END{print m}' /sys/class/thermal/thermal_zone*/temp)
      printf 'WAIT,%s,%s,%s,%s\n' "$cluster" "$f" "$max" "$t" >> "$s/sweep.log"
      [ "$t" -lt 400 ] || { echo SAFETY_HOLD >> "$s/sweep.log"; exit 1; }
      if [ "$CPU_BENCH_THERMAL_POLICY" = low-temperature ]; then
        [ "$max" -lt 50000 ] || { echo LOW_TEMPERATURE_HOLD >> "$s/sweep.log"; exit 1; }
      fi
      if [ "$t" -le 390 ] && [ "$max" -le 44000 ]; then break; fi
      [ "$waits" -lt 24 ] || { echo BASELINE_COOLING_HOLD >> "$s/sweep.log"; exit 1; }
      $b sleep 5; waits=$((waits+1))
    done
    name=$cluster-$f-screen10
    echo CASE=$name >> "$s/sweep.log"
    if [ "$cluster" = little ]; then cap0=$f; cap4=825600; else cap0=300000; cap4=$f; fi
    $b sh "$s/run-case.sh" "$cap0" "$cap4" 10 "$cpus" "$name" > "$s/$name.launch.log" 2>&1
    [ ! -d /sys/class/net/usb0 ] || { echo USB_BASELINE_CHANGED >> "$s/sweep.log"; exit 1; }
    [ "$($b cat "$s/cases/$name/restore.rc")" = 0 ]
    echo COMPLETED=$name >> "$s/sweep.log"
    $b sleep 5
  done
done
echo INITIAL_SCREEN_COMPLETE >> "$s/sweep.log"
