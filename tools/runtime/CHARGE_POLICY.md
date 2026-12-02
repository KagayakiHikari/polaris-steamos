# Experimental charge policy prototype

This host-side prototype does not change the thermal policy. The Polaris profile is locked to an actual SOC window of 97% resume / 99% hold and maps displayed SOC values of 99% or 100% to 100%. It remains `enabled: false`, `capabilities_verified: false`, with no selected supply names. The display mapping is output-only: it does not alter fuel-gauge readings, sysfs SOC, or charger inputs. Values outside the valid SOC range fail before a display value is produced.

A requested hold is a controller intent. The status reports actual SOC, display SOC, `hold_requested`, and `power_deficit: null` with `power_deficit_measured: false`. It does not infer that input power is bypassing the battery or that the device has an electrical power deficit. `online` remains separately reported so the USB input state can be seen; no claim about current delivery is made.

The fixed Polaris ceiling applies in both `normal` and `window` mode: inhibit at actual SOC >=99%, retain through 98%, and release at <=97%. `hold` requests inhibition whenever the input is confirmed online. CLI threshold overrides are rejected for a fixed profile. Generic profiles keep invocation-level threshold overrides and normal mode behavior. `--controls show|hide` affects only which command options are listed by `--show-config`; it cannot disable protection or alter fixed thresholds.

The live backend only writes standard `charge_behaviour` values `auto` and `inhibit-charge`. It does not read `STATUS` or `input_suspend`, or access raw registers. Battery `temp` is interpreted in tenths of a degree Celsius. Both behaviors and baseline `auto` are required at startup. External behavior changes are not overwritten. Invalid telemetry, temperature below the configured 10°C floor, or temperature at/above the 45°C ceiling latches an owned inhibit; cleanup restores automatic charging only after a fresh valid in-range sample. These are prototype strategy guards, not JEITA implementation.

OEM evidence says pack float voltage must not exceed 4.4 V, and above 45.1°C must fall to 4.1 V. FCC at that temperature is 1.55 A for the Itech pack and 1.65 A for the other two packs; low-temperature FCC is also lower. The generic behavior policy does not implement these pack-specific limits. A separate board/kernel review must establish that JEITA protections remain active in every policy mode before any live profile is enabled. The 110°C device thermal critical trip is outside this code and is never changed.

## Host-only tests

Run from the repository root with Python 3:

```sh
python3 -m unittest discover -s tools/runtime -p 'test_charge_policy.py' -v
```

Tests use `MemoryBackend` and do not write sysfs. Coverage includes locked 97/99 behavior, actual/display SOC separation, 99/100 display mapping, 98% retention, release at 97%, invalid SOC rejection, generic-board non-mapping, locked CLI thresholds, control visibility, disabled Polaris profile, and fail-closed temperature/telemetry cleanup. These tests are not device evidence.

## Future live gate

The Polaris profile stays disabled and selectors stay null. Before any device use, gather a read-only power_supply inventory, confirm exact supply names/types, confirm required interfaces and enum values, and review kernel/board capabilities including OEM JEITA limits. Host test success is insufficient to enable the profile. No service installation, profile enabling, or device write is authorized by this host work.

Fixed-profile shutdown rereads SOC: above the lower97% boundary it retains owned inhibit and reports a nonzero stop result. Startup refuses non-auto state; restart adoption requires further driver ownership work. This is a host prototype, not an enabled battery protection service.

Fixed-profile cable disconnect/reconnect retains an already owned high-SOC inhibit until<=97%; offline startup issues no new write.36 host tests pass; not live-enabled.

Latest Polaris deployment choice: default charge.profile.json is disabled/nonfixed, normal mode, no SOC remapping. charge.fixed99.experimental.profile.json retains disabled future99% behavior. Current hardware charging ownership is preserved; this is not a usable verified bypass API.
