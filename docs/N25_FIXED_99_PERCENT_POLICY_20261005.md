# Polaris fixed 99% policy — host review (2026-10-05)

The checked-in Polaris charge profile now describes a locked actual-SOC hysteresis window: request charge inhibition at 99% or higher and release at 97% or lower. At 98%, an existing inhibit is retained. The profile remains disabled and capability verification remains false; supply selectors remain unset.

The runtime reports `actual_soc_percent` separately from `display_soc_percent`. For the fixed Polaris profile, actual values 99 and 100 display as 100, while the actual value and underlying telemetry stay unchanged. Invalid SOC values fail validation before mapping. Generic profiles do not use this display mapping and retain their configurable thresholds.

`normal` and `window` both enforce the fixed Polaris 97/99 ceiling. `hold` requests inhibition while online. Fixed-profile CLI threshold overrides are rejected. Showing or hiding the CLI option listing does not change behavior. `hold_requested` describes controller intent only; `power_deficit` is null and explicitly unmeasured. No electrical bypass or input-current delivery is inferred.

Host-only validation: `python -m unittest discover -s tools/runtime -p test_charge_policy.py -v`. Tests use the simulator. Device inventory, driver semantics, input-power behavior, and JEITA preservation remain unverified, and no live profile enable or device test was performed.

## Root review — fixed >=99 policy

Authoritative user boundary is actual SOC >=99%, not equality alone. Root reran all 33 simulator tests in Ubuntu-24.04: PASS. The first root run rejected the Windows-mounted board file as group/world writable; the board-profile test was corrected to validate an identical-byte private 0600 temporary copy, without weakening production permission checks. The second run passed all 33 tests.

Frozen evidence: artifacts/N25-CHARGE-POLICY-HOST-R3-20261005, including source, disabled board profile, host test log and hashes. Actual SOC remains distinct from displayed SOC; >=99 maps to displayed 100, 98 retains an existing hold, <=97 releases. Fixed thresholds cannot be overridden. This implements host policy/status output only: there is no integrated battery UI or live automatic policy enabled. Driver protection/restore validation and adequate external input power remain gates before device enable. Inhibit-charge does not prove battery electrical isolation or zero battery current under load.

## Subsequent root lifecycle review
Fixed-policy close now retains owned inhibit at SOC>97;35 host tests PASS. Restart adoption remains blocked. See N25_JEITA_OWNERSHIP_EXIT_SAFETY_AUDIT_20261005.md. No live enable.
