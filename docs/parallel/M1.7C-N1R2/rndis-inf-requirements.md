# M1.7C-N1R2 INF requirements

The inbox `netrndis.inf` supplies the RNDIS6 install sections and service
recipe, but it is a template rather than a device-specific D004 match.

The eventual narrow INF, if required after live enumeration, must:

1. match only the observed RNDIS child hardware ID for `VID_18D1&PID_D004`;
2. include `netrndis.inf` and need `usbrndis6.ndi` / its services;
3. avoid parent-level matches, wildcards, ADB IDs, D001, D002, and D003;
4. contain no unrelated Xiaomi or Android functions.

No template was emitted in this offline step. Guessing `MI_01` or another
interface number before the descriptor is observed would make the INF audit
less reliable.
