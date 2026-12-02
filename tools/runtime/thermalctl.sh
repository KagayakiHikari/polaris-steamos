#!/bin/sh
# Runtime passive-trip policy. Never source user configuration or write critical trips.
set -eu
SYS=${THERMAL_SYSFS_ROOT:-/sys/class/thermal}
STATE=${THERMAL_STATE_DIR:-/run/steamos-thermal}
BOARD=${THERMAL_BOARD_PROFILE:-/etc/steamos/thermal.profile}
run() { if [ -x /bin/busybox ]; then /bin/busybox "$@"; else command "$@"; fi; }
die() { printf 'THERMAL_ERROR=%s\n' "$*" >&2; exit 1; }
uint() { case "$1" in ''|*[!0-9]*|0[0-9]*) return 1;; esac; [ "${#1}" -le 6 ]; }
[ "$(run id -u)" = 0 ] || die 'administrator required'
[ -f "$BOARD" ] || die 'device profile missing'
ZONES= MIN= MAX= UPPER= CRITICAL=
while IFS='=' read -r k v || [ -n "$k" ]; do
    case "$k" in ''|'#'*) continue;;
      cpu_zone_types) ZONES=$v;; minimum_start_c) MIN=$v;; maximum_start_c) MAX=$v;;
      maximum_upper_c) UPPER=$v;; critical_c) CRITICAL=$v;; *) die 'unknown device profile key';;
    esac
done < "$BOARD"
for n in "$MIN" "$MAX" "$UPPER" "$CRITICAL"; do uint "$n" || die 'invalid device bounds'; done
[ "$MIN" -lt "$MAX" ] && [ "$MAX" -lt "$UPPER" ] && [ "$UPPER" -lt "$CRITICAL" ] || die 'unordered device bounds'
[ -n "$ZONES" ] || die 'no device zones'
for z in $ZONES; do case "$z" in *[!a-zA-Z0-9_-]*) die 'invalid zone type';; esac; done
run mkdir -p "$STATE"
run chmod 700 "$STATE"
LOCK=$STATE/operation.lock
run mkdir "$LOCK" 2>/dev/null || die 'another thermal operation is active'
release_lock() { rc=$?; trap - EXIT HUP INT TERM; run rmdir "$LOCK"; exit "$rc"; }
trap release_lock EXIT
trap 'exit 130' HUP INT TERM
CONF=$STATE/thermal.conf
VISIBLE=0 START=$MAX HIGH=$UPPER PROFILE=kernel
if [ -e "$CONF" ]; then
    [ -f "$CONF" ] && [ ! -L "$CONF" ] || die 'configuration must be a regular file'
    seen='|'
    while IFS='=' read -r k v || [ -n "$k" ]; do
        case "$k" in ''|'#'*) continue;; esac
        case "$seen" in *"|$k|"*) die 'duplicate setting';; esac
        seen="$seen$k|"
        case "$k" in controls_visible) VISIBLE=$v;; cpu_start_c) START=$v;; cpu_upper_c) HIGH=$v;;
          profile) PROFILE=$v;; *) die 'unknown setting';;
        esac
    done < "$CONF"
fi
validate() {
    case "$VISIBLE" in 0|1) :;; *) die 'visibility must be 0 or 1';; esac
    for n in "$START" "$HIGH"; do uint "$n" || die 'settings must be unsigned decimal integers'; done
    [ "$START" -ge "$MIN" ] && [ "$START" -le "$MAX" ] || die 'start outside device bounds'
    [ "$HIGH" -ge $((START+2)) ] && [ "$HIGH" -le "$UPPER" ] || die 'upper outside ordered device bounds'
    case "$PROFILE" in kernel|balanced|cool|custom) :;; *) die 'unknown profile';; esac
}
validate
save() {
    tmp=$STATE/config.$$.tmp
    (umask 077; printf 'controls_visible=%s\ncpu_start_c=%s\ncpu_upper_c=%s\nprofile=%s\n' "$VISIBLE" "$START" "$HIGH" "$PROFILE" > "$tmp")
    run mv "$tmp" "$CONF"
}
summary() { printf 'controls_visible=%s\nprofile=%s\ncpu_start_c=%s\ncpu_upper_c=%s\ncritical_c=%s\n' "$VISIBLE" "$PROFILE" "$START" "$HIGH" "$CRITICAL"; }
# Resolve zone and trip identities from type, not global sysfs indices.
inventory() {
    for want in $ZONES; do
        found=
        for z in "$SYS"/thermal_zone*; do
            [ -f "$z/type" ] || continue
            [ "$(run cat "$z/type")" = "$want" ] || continue
            [ -z "$found" ] || die 'duplicate thermal zone type'
            found=$z
        done
        [ -n "$found" ] || die "missing $want"
        a= b= c=
        for f in "$found"/trip_point_*_type; do
            [ -f "$f" ] || continue
            stem=${f%_type}
            case "$(run cat "$f")" in
              passive) if [ -z "$a" ]; then a=$stem; elif [ -z "$b" ]; then b=$stem; else die 'more than two passive trips'; fi;;
              critical) [ -z "$c" ] || die 'multiple critical trips'; c=$stem;;
            esac
        done
        [ -n "$a" ] && [ -n "$b" ] && [ -n "$c" ] || die 'unsupported trip topology'
        va=$(run cat "${a}_temp"); vb=$(run cat "${b}_temp")
        if [ "$va" -gt "$vb" ]; then t=$a; a=$b; b=$t; fi
        [ "$(run cat "${c}_temp")" = $((CRITICAL*1000)) ] || die 'critical protection differs from reviewed board profile'
        printf '%s|%s|%s|%s\n' "$found" "$a" "$b" "$c"
    done
}
apply() {
    lock=$LOCK
    snap=$lock/snapshot
    rollback_needed=0
    had_config=0
    if [ -e "$CONF" ]; then run cp "$CONF" "$lock/config.before"; had_config=1; fi
    cleanup() {
        rc=$?
        trap - EXIT HUP INT TERM
        if [ "$rollback_needed" = 1 ]; then
            rollback_ok=1
            while IFS='|' read -r a b va vb; do
                printf '%s\n' $((UPPER*1000)) > "${b}_temp" || rollback_ok=0
                printf '%s\n' "$va" > "${a}_temp" || rollback_ok=0
                printf '%s\n' "$vb" > "${b}_temp" || rollback_ok=0
                [ "$(run cat "${a}_temp")" = "$va" ] && [ "$(run cat "${b}_temp")" = "$vb" ] || rollback_ok=0
            done < "$snap"
            if [ "$had_config" = 1 ]; then
                run cp "$lock/config.before" "$lock/config.restore" && run mv "$lock/config.restore" "$CONF" || rollback_ok=0
                run cmp -s "$lock/config.before" "$CONF" || rollback_ok=0
            else
                run rm -f "$CONF" || rollback_ok=0
                [ ! -e "$CONF" ] || rollback_ok=0
            fi
            printf 'ROLLBACK_VERIFIED=%s\n' "$rollback_ok" >&2
            [ "$rollback_ok" = 1 ] || rc=1
        fi
        run rm -f "$lock/topology" "$snap" "$lock/config.before" "$lock/config.restore"
        run rmdir "$lock"
        exit "$rc"
    }
    trap cleanup EXIT
    trap 'exit 130' HUP INT TERM
    inventory > "$lock/topology"
    while IFS='|' read -r z a b c; do
        va=$(run cat "${a}_temp"); vb=$(run cat "${b}_temp")
        ha=$(run cat "${a}_hyst"); hb=$(run cat "${b}_hyst")
        for n in "$va" "$vb" "$ha" "$hb"; do uint "$n" || die 'invalid kernel trip value'; done
        [ "$va" -ge $((MIN*1000)) ] && [ "$vb" -le $((UPPER*1000)) ] && [ "$va" -lt "$vb" ] || die 'unreviewed existing passive range'
        [ -w "${a}_temp" ] && [ -w "${b}_temp" ] || die 'passive thresholds not writable'
        printf '%s|%s|%s|%s\n' "$a" "$b" "$va" "$vb" >> "$snap"
    done < "$lock/topology"
    rollback_needed=1
    while IFS='|' read -r z a b c; do
        # Temporary upper threshold prevents an inverted pair during either direction.
        printf '%s\n' $((UPPER*1000)) > "${b}_temp"
        printf '%s\n' $((START*1000)) > "${a}_temp"
        printf '%s\n' $((HIGH*1000)) > "${b}_temp"
        [ "$(run cat "${a}_temp")" = $((START*1000)) ] && [ "$(run cat "${b}_temp")" = $((HIGH*1000)) ] || die 'passive readback mismatch'
        [ "$(run cat "${c}_temp")" = $((CRITICAL*1000)) ] || die 'critical readback mismatch'
    done < "$lock/topology"
    save
    rollback_needed=0
    printf 'THERMAL_POLICY_APPLIED=1\n'
}
case "${1:-status}" in
  status) summary; inventory > "$STATE/status.$$"; while IFS='|' read -r z a b c; do printf 'zone=%s temp_mC=%s passive_mC=%s,%s critical_mC=%s\n' "$(run cat "$z/type")" "$(run cat "$z/temp")" "$(run cat "${a}_temp")" "$(run cat "${b}_temp")" "$(run cat "${c}_temp")"; done < "$STATE/status.$$"; run rm "$STATE/status.$$";;
  show|hide) [ "$#" = 1 ] || die 'usage: thermalctl show|hide'; [ "$1" = show ] && VISIBLE=1 || VISIBLE=0; save; summary;;
  set) [ "$#" = 3 ] || die 'usage: thermalctl set START_C UPPER_C'; START=$2 HIGH=$3 PROFILE=custom; validate; apply; summary;;
  profile) [ "$#" = 2 ] || die 'usage: thermalctl profile kernel|balanced|cool'; PROFILE=$2; case "$2" in kernel) START=$MAX HIGH=$UPPER;; balanced) START=70 HIGH=80;; cool) START=65 HIGH=75;; *) die 'unknown profile';; esac; validate; apply; summary;;
  apply) [ "$#" = 1 ] || die 'usage: thermalctl apply'; apply; summary;;
  *) die 'usage: thermalctl status|show|hide|set|profile|apply';;
esac
