# M1.7C-N1R2 live test plan

This document is preparation only. The next authorized live test is one
RAM-only boot of the candidate, followed by the proven D001 ACM check. Only
after the user explicitly invokes `/sbin/m1.7c-test-rndis` should Windows USB
enumeration be recorded.

Record, without installing drivers:

- composite parent hardware IDs and `usbccgp` binding;
- ACM child port and `usbser` binding;
- RNDIS child hardware/compatible IDs and the exact driver/provider result;
- network adapter presence and address state;
- helper log, including the 45-second fallback and D001 recovery.

If Windows reports an unknown RNDIS child, stop at enumeration and use the
observed interface ID for a later narrow INF review. Do not retry with another
PID in the same session.
