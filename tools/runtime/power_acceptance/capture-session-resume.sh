#!/usr/bin/env bash
# N25 candidate only. This intentionally performs one suspend request when
# invoked with --arm and the exact current boot ID. It must be artifact-reviewed
# for the target boot before use. Do not run from rescue or over a remote-only
# session; RTC wake is the recovery path if the display/USB do not return.
set -Eeuo pipefail
umask 077

die() { printf 'HOLD: %s\n' "$*" >&2; exit 1; }
[[ ${EUID} -eq 0 ]] || die 'run as root in the reviewed Arch session'
[[ ${1-} == --arm && $# == 2 ]] || die 'requires --arm <expected-boot-id>; candidate is not an inventory command'
expected_boot=$2
boot_id=$(< /proc/sys/kernel/random/boot_id)
[[ $boot_id == "$expected_boot" ]] || die 'boot ID mismatch; do not reuse a stale arm token'
root_fs=$(findmnt -n -o FSTYPE /)
[[ $root_fs == tmpfs ]] || die 'root must be the reviewed local tmpfs Arch root'
[[ -r /etc/os-release ]] || die 'Arch os-release is unavailable'
os_id=$(sed -n 's/^ID=//p' /etc/os-release | tr -d '"' | head -n1)
[[ $os_id == arch || $os_id == archarm ]] || die 'root OS is not Arch/Arch ARM'
[[ $(ps -p 1 -o comm= | tr -d '[:space:]') == systemd ]] || die 'PID 1 is not systemd'
[[ $(findmnt -n -o FSTYPE /run) == tmpfs ]] || die '/run must be tmpfs for this RAM-only capture'
[[ -w /sys/power/state && -r /sys/power/mem_sleep ]] || die 'kernel suspend interface unavailable'
grep -q '\[s2idle\]' /sys/power/mem_sleep || die 's2idle is not the selected mode'
[[ -e /sys/class/rtc/rtc0/wakealarm && $(< /sys/class/rtc/rtc0/device/power/wakeup) == enabled ]] || die 'reviewed RTC wake source missing/disabled'
[[ -e /sys/power/wakeup_count ]] || die 'wakeup_count race gate unavailable'
[[ -r /sys/power/suspend_stats/success && -r /sys/power/suspend_stats/fail ]] || die 'suspend statistics unavailable'
grep -q 'pm8xxx_rtc_alarm' /proc/interrupts || die 'expected RTC alarm IRQ label is absent; review this kernel before arming'
[[ -r /sys/class/rtc/rtc0/wakealarm ]] || die 'RTC wakealarm is unreadable'
existing_alarm=$(< /sys/class/rtc/rtc0/wakealarm)
[[ -z $existing_alarm || $existing_alarm == 0 ]] || die 'RTC alarm is already armed; preserve existing alarm'
[[ -e /run/n25-session-ready ]] || die 'human must create /run/n25-session-ready after confirming active session and recovery path'

base=/run/n25-session-resume
[[ ! -e $base ]] || die "$base already exists; preserve prior capture"
install -d -m 0700 "$base"
exec > >(tee -a "$base/harness.log") 2>&1

snapshot() {
  local phase=$1 p n
  {
    printf 'phase=%s\nboot_id=%s\n' "$phase" "$(< /proc/sys/kernel/random/boot_id)"
    printf 'uptime='; cat /proc/uptime
    printf 'mem_sleep='; cat /sys/power/mem_sleep
    printf 'suspend_success='; cat /sys/power/suspend_stats/success
    printf 'suspend_fail='; cat /sys/power/suspend_stats/fail
    printf 'rtc_epoch='; cat /sys/class/rtc/rtc0/since_epoch
    printf 'rtc_alarm=%s\n' "$(< /sys/class/rtc/rtc0/wakealarm)"
    for p in /sys/class/power_supply/*; do
      [[ -d $p ]] || continue
      n=${p##*/}; [[ $n == *battery* || $n == *usb* || $n == *charger* ]] || continue
      for f in type online status capacity voltage_now current_now charge_behaviour; do
        if [[ -e $p/$f ]]; then
          [[ -r $p/$f ]] || die "power-supply attribute unreadable: $p/$f"
          printf 'supply.%s.%s=%s\n' "$n" "$f" "$(< "$p/$f")"
        else
          printf 'supply_attribute.%s.%s=absent\n' "$n" "$f"
        fi
      done
      if [[ -e $p/charge_behaviour ]]; then
        [[ -r $p/charge_behaviour ]] || die "charger policy unreadable: $p/charge_behaviour"
        printf 'charger_policy.%s=%s\n' "$n" "$(< "$p/charge_behaviour")"
      else
        printf 'charger_policy.%s=unavailable\n' "$n"
      fi
    done
    # Record connector state only. Do not collect input device names or values.
    for p in /sys/class/drm/*; do
      [[ -e $p/status ]] || continue
      [[ -r $p/status ]] || die "DRM connector status unreadable: $p/status"
      printf 'drm.%s=%s\n' "${p##*/}" "$(< "$p/status")"
    done
    # Only count Bluetooth connections; never emit addresses or device names.
    if command -v bluetoothctl >/dev/null 2>&1; then
      if bt_count=$(bluetoothctl devices Connected 2>/dev/null | wc -l); then
        printf 'bluetooth_connected_count=%s\n' "$bt_count"
      else
        printf 'bluetooth_connected_count=unavailable\n'
      fi
    else
      printf 'bluetooth_connected_count=unavailable\n'
    fi
    for p in /sys/class/thermal/thermal_zone*; do
      [[ -r $p/type ]] || die "thermal type unreadable: $p"
      n=$(< "$p/type")
      printf 'thermal.%s.type=%s\n' "${p##*/}" "$n"
      [[ -r $p/temp ]] || die "thermal temperature unreadable: $p"
      printf 'thermal.%s.temp=%s\n' "${p##*/}" "$(< "$p/temp")"
      for trip in "$p"/trip_point_*_type; do
        [[ -r $trip ]] || die "thermal trip type unreadable: $trip"
        local ix=${trip##*trip_point_}; ix=${ix%_type}
        [[ -r ${p}/trip_point_${ix}_temp ]] || die "thermal trip temperature unreadable: ${p}/trip_point_${ix}_temp"
        printf 'thermal.%s.trip%s=%s,%s\n' "${p##*/}" "$ix" "$(< "$trip")" "$(< "${p}/trip_point_${ix}_temp")"
      done
    done
    for p in /sys/bus/usb/devices/*/power; do
      [[ -d $p ]] || continue
      printf 'usb.%s=' "$(basename "$(dirname "$p")")"
      for f in control wakeup runtime_status; do [[ -r $p/$f ]] && printf '%s:%s ' "$f" "$(< "$p/$f")"; done
      printf '\n'
    done
    printf 'graphics_processes=%s\n' "$(ps -eo comm= | grep -Ei 'gamescope|vkcube|FEX|fex' | sort -u | paste -sd ',' || true)"
    printf 'thermal_critical='; for p in /sys/class/thermal/thermal_zone*/trip_point_*_type; do [[ -r $p && $(< "$p") == critical ]] || continue; printf '%s=%s ' "$p" "$(< "${p%_type}_temp")"; done; printf '\n'
  } > "$base/$phase.state"
  dmesg 2>&1 | sed -E 's/(serialno|imei|meid|cpuid|serial)[=: ][^ ,;]+/\1=<redacted>/Ig' > "$base/dmesg.$phase"
}

alarm_owned=0
armed_alarm=
cleanup_alarm() {
  rc=$?
  trap - EXIT
  if (( alarm_owned )); then
    current_alarm=$(< /sys/class/rtc/rtc0/wakealarm 2>/dev/null || true)
    if [[ -n $current_alarm && ( $current_alarm == "$armed_alarm" || ( $current_alarm -ge $((rtc+59)) && $current_alarm -le $((rtc+62)) ) ) ]]; then
      printf '0\n' > /sys/class/rtc/rtc0/wakealarm || printf 'cleanup_alarm=failed\n' >> "$base/harness.log"
    fi
  fi
  exit "$rc"
}
trap cleanup_alarm EXIT

snapshot before
cp /proc/interrupts "$base/interrupts.before"
cat /proc/diskstats > "$base/diskstats.before"
for p in /sys/block/*/stat; do [[ -r $p ]] && printf '%s %s\n' "${p%/stat}" "$(< "$p")"; done > "$base/block.before"
before_success=$(< /sys/power/suspend_stats/success)
before_fail=$(< /sys/power/suspend_stats/fail)
before_irq=$(awk '/pm8xxx_rtc_alarm/ {for(i=2;i<=NF && $i ~ /^[0-9]+$/;i++) n+=$i} END{print n+0}' /proc/interrupts)
rtc=$(< /sys/class/rtc/rtc0/since_epoch)
alarm_owned=1
printf '+60\n' > /sys/class/rtc/rtc0/wakealarm
alarm=$(< /sys/class/rtc/rtc0/wakealarm)
armed_alarm=$alarm
(( alarm >= rtc + 59 && alarm <= rtc + 62 )) || die 'RTC alarm readback outside 60-second window'
wc=$(< /sys/power/wakeup_count)
printf '%s\n' "$wc" > /sys/power/wakeup_count || die 'wakeup race gate failed'
printf 'single_suspend_request=s2idle rtc_alarm=%s\n' "$alarm"
printf 'mem\n' > /sys/power/state

snapshot after
cp /proc/interrupts "$base/interrupts.after"
cat /proc/diskstats > "$base/diskstats.after"
for p in /sys/block/*/stat; do [[ -r $p ]] && printf '%s %s\n' "${p%/stat}" "$(< "$p")"; done > "$base/block.after"
after_success=$(< /sys/power/suspend_stats/success)
after_fail=$(< /sys/power/suspend_stats/fail)
after_irq=$(awk '/pm8xxx_rtc_alarm/ {for(i=2;i<=NF && $i ~ /^[0-9]+$/;i++) n+=$i} END{print n+0}' /proc/interrupts)
printf 'suspend_success_delta=%s\nsuspend_fail_delta=%s\nrtc_irq_before=%s\nrtc_irq_after=%s\n' \
  "$((after_success-before_success))" "$((after_fail-before_fail))" "$before_irq" "$after_irq" | tee "$base/result.txt"
[[ $(sed -n 's/^boot_id=//p' "$base/after.state" | head -n1) == "$boot_id" ]] || die 'boot changed: full resume not established'
[[ $after_success -eq $((before_success+1)) && $after_fail -eq $before_fail ]] || die 'suspend statistics gate failed'
(( after_irq > before_irq )) || die 'RTC alarm IRQ did not advance'
grep '^charger_policy\.' "$base/before.state" | sort > "$base/policy.before" || true
grep '^charger_policy\.' "$base/after.state" | sort > "$base/policy.after" || true
cmp -s "$base/policy.before" "$base/policy.after" || die 'charge_behaviour changed across suspend; policy restoration unverified'
grep -E '^thermal_critical=' "$base/before.state" > "$base/critical.before" || true
grep -E '^thermal_critical=' "$base/after.state" > "$base/critical.after" || true
cmp -s "$base/critical.before" "$base/critical.after" || die 'critical thermal trip set changed across suspend'
grep -E '^supply\..+\.(online|status|charge_behaviour)=' "$base/before.state" | sort > "$base/supplies.before" || true
grep -E '^supply\..+\.(online|status|charge_behaviour)=' "$base/after.state" | sort > "$base/supplies.after" || true
cmp -s "$base/supplies.before" "$base/supplies.after" || die 'charger online/status/policy changed across suspend'
validator=$(dirname "$0")/validate_session_capture.py
[[ -r $validator ]] || die 'mandatory session capture validator is missing'
python3 "$validator" "$base" | tee -a "$base/result.txt"
printf 'RESULT=SOFTWARE_GATES_ONLY; signed human readiness and physical display/input confirmation remain required\n' | tee -a "$base/result.txt"
