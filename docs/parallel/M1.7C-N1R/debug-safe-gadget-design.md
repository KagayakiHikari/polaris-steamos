# M1.7C-N1R — debug-safe gadget design

The new initramfs candidate keeps the proven channel first:

1. Mount the required virtual filesystems and load only the exact-release ACM module set.
2. Create and bind one D001 ACM-only gadget after all ConfigFS entries succeed.
3. Keep PID 1 and an independent USB worker alive; a lost session does not terminate the rescue supervisor.
4. Do not load NCM, do not create D002, and do not invoke the composite helper during boot.
5. Expose the composite experiment only as `/sbin/m1.7c-test-composite` for an explicit future shell command.

Kernel, DTB, boot header, cmdline and frozen M1.3B root tree are unchanged. Only the new init and manual helper are added to a unique staging tree.
