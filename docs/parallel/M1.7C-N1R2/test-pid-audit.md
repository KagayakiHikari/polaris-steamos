# M1.7C-N1R2 test PID audit

Selected manual RNDIS PID: **D004** (`USB\VID_18D1&PID_D004`).

The installed Windows INF scan found no occurrence of the exact D004 parent
hardware ID and no parent-level Xiaomi OEM match for it. Existing reservations
remain:

- D001: proven ACM rescue;
- D002: existing Android/ADB OEM binding;
- D003: prior NCM composite experiment and its failed Windows child binding.

D004 is therefore a fresh diagnostic identity, not a claim of automatic driver
support. The live test must record every parent and child hardware ID before
any INF decision is made.
