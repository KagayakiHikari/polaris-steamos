# M1.7C-N1 — composite USB gadget design

Status: offline candidate design only; not booted or enumerated.

The gadget has one ConfigFS configuration containing ACM and NCM before its only normal UDC bind:

- ACM: function instance acm.usb0, preserving ttyGS0 rescue/control.
- NCM: function instance ncm.usb0, with deterministic device MAC 02:00:00:00:00:03 and host MAC 02:00:00:00:00:04.
- ConfigFS attribute names dev_addr and host_addr were confirmed in the frozen drivers/usb/gadget/function/f_ncm.c source.

USB identity policy:

- VID:PID 18D1:D001 remains the known ACM-only rescue identity and fallback.
- VID:PID 18D1:D002 is reserved for this experimental ACM+NCM candidate.
- No existing M1.3B artifact is replaced or modified.

The composite descriptor sets bDeviceClass/subclass/protocol to EF/02/01; the ACM fallback retains the known D001-style communications class. ACM and NCM functions are both created and linked before binding. ConfigFS function creation or NCM module failure selects ACM-only D001 before UDC bind. A USB0 IP setup failure is logged as USB0_SETUP_FAIL while ttyGS0 remains available.

State flow: S00 boot → S10 mounts → S20 ACM modules → S30 NCM modules → S40 create complete configuration → S50 bind → S60 configure usb0 → S70 rescue ready. NCM module/config failure logs NCM_FAIL and attempts the ACM-only path. No DHCP, default route, systemd start, automatic NFS mount, reboot, or persistent storage access is present.

The UDC selection retains the proven M1.3B policy: accept exactly one UDC, or uniquely match the Polaris USB node usb@a600000; ambiguous identity means no bind.

ConfigFS detail found in the final static review: creating the gadget automatically provides its `strings/`, `configs/`, and `functions/` parent groups. The candidate creates only `strings/0x409`, `configs/c.1`, and the ACM/NCM function instances; it does not mkdir or rmdir those kernel-provided parents. The first offline candidate was preserved under `artifacts/M1.7C-N1/superseded-r1/` and is explicitly not bootable/current because it attempted to create those parents.

Unverified at this stage: host driver binding, descriptor acceptance by Windows 10 19045, ACM and NCM simultaneous enumeration, actual net-device name, and real link/IP reachability.
