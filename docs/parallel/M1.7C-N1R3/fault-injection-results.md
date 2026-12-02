# M1.7C-N1R3 offline fault-injection results

Executed against a mock ConfigFS backend; no phone or Windows device access.
The test runner used shortened timing values only inside the mock environment;
the candidate defaults remain 45 seconds and 60 seconds.

| Test | Result |
|---|---|
| Normal D001 → D004 → D001 | PASS |
| D004 setup failure → D001 | PASS |
| RNDIS setup failure → D001 | PASS |
| Artificial worker hang → watchdog D001 recovery | PASS |
| Request with disconnected stdin/HUP-like invocation | PASS |
| Duplicate trigger | PASS; `TEST_ALREADY_RUNNING` |
| Partial teardown failure → best-effort D001 | PASS |

Each case verified final state `D001_READY` and final product ID `0xd001`.
