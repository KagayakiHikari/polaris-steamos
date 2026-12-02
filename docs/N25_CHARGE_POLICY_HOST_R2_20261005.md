# Charge policy host review — R2 (2026-10-05)

This is a host-side policy prototype review, not a completed hardware safety contract. The Polaris profile remains disabled, has no supply selectors, and keeps `capabilities_verified: false`. No device interaction occurred.

The controller supports `normal`, `window`, and `hold`, with adjustable invocation-level capacity thresholds and configurable board-profile temperature limits. Existing profiles without `min_battery_temp_c` use a 10°C floor. Window hysteresis requires at least a two-point gap. CLI `--controls show|hide` only controls whether `--show-config` lists options; this is not an interactive interface and values are not persisted.

When telemetry fails, temperature is below the configured floor, or temperature reaches the ceiling, the controller latches any owned inhibit. Cleanup releases it only after fresh temperature telemetry is valid and within the configured range. Cleanup also preserves ownership on read errors. This behavior is verified with the in-memory host backend; it does not establish charger driver behavior or guarantee that the driver actually inhibits current.

The host test suite passed on Windows: `python -m unittest discover -s tools/runtime -p test_charge_policy.py -v` (26 tests). It covers local config display, backward-compatible minimum-temperature default, cold/hot/unknown telemetry cleanup, and lock exclusion. A read-only live preflight, kernel/board capability review, pack-specific JEITA verification, and controlled device testing remain outstanding. No capability flag should be enabled based on these host tests.

Root于2026-10-05在Ubuntu-24.04独立运行同一26项测试，全部通过；这是Linux主机验证，不是手机部署/安全充电验收。
