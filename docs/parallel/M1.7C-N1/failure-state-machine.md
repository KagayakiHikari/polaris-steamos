# M1.7C-N1 — failure and rescue state machine

S00 boot → S10 proc/sys/dev/devpts/run/configfs mounts → S20 load ACM dependencies → S30 load NCM dependencies → S40 build complete ConfigFS composition → S50 bind UDC → S60 configure usb0 → S70 rescue ready.

- ACM dependency failure: log ACM_MODULE_FAIL; leave PID 1 alive with console rescue path; do not reboot.
- NCM module failure: log NCM_FAIL; build the D001 ACM-only gadget before binding.
- NCM ConfigFS creation failure: remove only the unbound ConfigFS candidate subtree, then attempt D001 ACM-only.
- UDC ambiguity: no bind; remain in console rescue.
- UDC bind failure: clean the unbound gadget state where possible; no reboot.
- usb0 absent or address setup failure: log USB0_SETUP_FAIL; keep ttyGS0 and the interactive rescue shell.
- No NFS automount occurs during boot.
- NFS request failure before mount move: unmount /newroot, clear the in-memory active flag, resume/restart the ACM rescue worker.
- Partial runtime mount move: move completed mounts back in reverse order, unmount /newroot, then return to rescue.
- Commit: stop the rescue worker only after validation and all mount moves succeed; execute BusyBox switch_root as PID 1 with /dev/ttyGS0 as console, targeting /bin/sh -i.

The handoff helper only writes an in-memory request to /run. PID 1 performs mount and switch_root because BusyBox's exact switch_root implementation rejects non-PID-1 callers. The rescue shell must be invoked with exec /sbin/m1.7c-nfs-handoff so PID 1 can retire the requesting session rather than leave two readers on ttyGS0.

Pre-commit failures return to ACM. After switch_root deletes the old initramfs, an exec failure cannot safely return to that old userspace; this is why the script validates shell, linker, directories, and console node before commit. The frozen cmdline retains panic=0, so no automatic kernel reboot is requested. This boundary is documented as an irrecoverable handoff failure, not falsely described as a rollback.
