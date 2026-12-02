# N25 JEITA ownership and fixed-policy exit audit — 2026-10-05

Scope: host source audit and simulator correction; no device writes or new boot.

## Source findings

Pinned OEM lineage-qpnp-smb2.c:120–132 defines JEITA compensation scales, 1948–1970 initializes compensation; lineage-smb-lib.c:114–179 reads thermal soft-limit status, obtains BMS temperature and dynamically rewrites compensation for hot/cold ranges. OEM defaults are2975000uA critical-low,1600000uA hot,2225000uA cool, with DT override properties parsed at qpnp-smb2.c:466–482. Polaris p0 DTS enables software JEITA and FG thresholds0/15/45/60. Runtime readout0/10/45/60 is not automatically the same effective threshold configuration.

The deployed R6 SMB2 probe only observes inherited charger configuration, then registers power_supply. It does not implement these OEM dynamic votes, JEITA workers or profile programming. No R6 probe write can account for the observed CCCOMP0x02. The value is inherited from earlier boot/firmware state; the exact earlier writer is not identified. Do not call that writer ABL or assume OEM initialization persists. Copying2225mA reduction into a currently1A nominal-FCC setup would mix two configurations and is prohibited without a complete reviewed charging contract. Current reduction50mA is not proof of effective hot/cold charge current, because no soft thermal limit was active in R6 and no cutoff test occurred.

Remaining gates: validated thermistor/peripheral mapping and sensor-invalid behavior; complete effective hard/soft thresholds/profile ownership; independent fault backstop with watchdog currently disabled; bounded inhibit and restoration state machine; service restart/suspend/crash transitions. No live AUTO/source restore/automatic99% enable is approved. Battery ID compatibility does not prove aftermarket pack health or chemistry.

## Fixed-policy exit defect and correction

Host review found that close() checked temperature but not fixed SOC hysteresis before releasing an owned inhibit. A service stop at99/100, or98 after a previous99 stop, could therefore release inhibition. Corrected close() rereads current SOC and retains the owned inhibit whenever fixed-profile actualSOC>97. Existing cold/hot/read-error checks still precede release. At<=97 a release is allowed only after telemetry and ownership checks, and still requires a verified hardware driver contract before live deployment.

35 simulator tests PASS, including exit at98/99/100 retaining inhibit and97 boundary release. Initial test run found two old test expectations that unconditionally closed a high-SOC fixed controller; those expectations were corrected to assert retention. Failure log is preserved as linux-host-tests-attempt1.log. Source/profile/test snapshot and final log frozen at artifacts/N25-CHARGE-POLICY-HOST-R4-20261005. Previously frozen R3 unchanged.

On a retained inhibit the process reports nonzero/error instead of claiming restore success. Current startup refuses to adopt any non-auto state, so automatic restart/adoption is deliberately unimplemented; it cannot silently re-enable charging. This is not a production lifecycle solution. Hard process death, hardware-source independence, stale-but-readable telemetry and fully integrated display UI remain unverified. Board enabled=false/capabilities_verified=false remains unchanged. Nothing in this report proves practical load bypass or battery isolation.