# M1.7C-N1R3 supervisor design

`/sbin/m1.7c-gadget-supervisor` is launched by `/init` before the rescue ACM
shell. Its stdin is `/dev/null`; stdout and stderr are redirected to
`/run/m1.7c-gadget-supervisor.log`. It does not open or reference ttyGS0,
COM, Windows, RNDIS networking, UFS, or NFS.

`/sbin/m1.7c-request-rndis-test` is trigger-only. It checks the supervisor PID
and state, uses an atomic request directory to reject duplicate requests, and
creates a trigger file. It does not touch ConfigFS or USB descriptors.

State flow:

```text
D001_READY → TESTING → FALLBACK → D001_READY
                           └──────→ FAILED
```

The worker owns D004 setup and the 45-second window. The watchdog owns the
single fallback call. It watches completion, abnormal worker exit, and the
60-second hard deadline. A fallback lock prevents concurrent fallback calls.

Fallback is best-effort: individual cleanup return codes are logged and do
not prevent the D001 recreation attempt. Internal validation requires the ACM
link and successful UDC bind.
