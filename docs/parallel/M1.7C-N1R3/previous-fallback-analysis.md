# M1.7C-N1R3 previous fallback analysis

Audited inputs:

- `artifacts/M1.7C-N1R2/init`
- `artifacts/M1.7C-N1R2/m1.7c-test-rndis`
- `artifacts/M1.7C-N1R2/build-candidate.sh`
- `artifacts/M1.7C-N2A-R3/d004-observation.txt`

## Confirmed

1. The old `/init` starts a ttyGS0 worker and creates the D001 gadget before
   the interactive ACM shell is exposed.
2. The old manual helper is executed by that ACM shell and inherits its
   stdin/stdout/stderr. It directly unbinds D001 before setting up D004.
3. The old helper keeps the 45-second `sleep` in the same foreground process
   that owns the shell session. Its `trap` is installed in that process only.
4. Setup uses explicit `|| exit 1` branches. Cleanup/fallback is reached by
   the shell trap, not by an independent process.
5. The live run observed D004 parent, ACM MI_00 and RNDIS MI_02, but D001 did
   not return after the observation window.

## Plausible

- Disconnecting ttyGS0 can affect the foreground helper's shell/session
  lifetime, because the helper is not detached from the ACM shell.
- A ConfigFS unbind or cleanup operation can block or fail while the helper is
  already the only process responsible for fallback.

## Not proven

- A specific SIGHUP was not captured.
- The exact command at which the old helper stopped was not captured.
- The live result alone does not prove that the kernel RNDIS function failed;
  Windows did observe the RNDIS child.

N1R3 therefore moves all gadget transition ownership into a process whose
stdin is `/dev/null`, whose output is a RAM log, and whose watchdog is separate
from the worker and the ACM shell.
