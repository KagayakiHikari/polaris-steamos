# M1.7C-N1R — automatic fallback design

The manual composite helper has a fixed 45-second observation window. It records every critical ConfigFS operation and return status, binds the D003 composite once, records USB/network state, then unbinds and reconstructs D001 ACM-only. An exit/error trap also requests the same fallback.

The persistent init worker is the final recovery mechanism: after the composite session disappears, it continues running and respawns an ACM shell when `/dev/ttyGS0` returns. The helper does not depend on NCM, Windows networking, or a host COM port to perform fallback.
