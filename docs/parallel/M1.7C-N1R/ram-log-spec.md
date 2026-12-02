# M1.7C-N1R — runtime log specification

Boot log: `/run/m1.7c-n1r-init.log`. Required markers include `S00`, selected UDC, D001 ConfigFS completion, D001 bind result, ttyGS0 readiness, and rescue-worker start.

Composite log: `/run/m1.7c-composite-test.log`. Required markers include test PID/window, each checked command and status, old-gadget cleanup, ConfigFS links before bind, one composite bind, UDC, usb0 address/carrier/operstate, the observation window, and automatic D001 fallback result.

No UFS access, systemd start, network route, or persistent write is part of this candidate.
