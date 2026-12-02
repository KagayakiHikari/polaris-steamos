# M1.4 non-writing first-boot plan

Status: PLAN ONLY. M1.3B completed offline verification; no device commands executed.

## Intended test

The intended command is `fastboot boot boot-m1.3b-firstboot.img`.
After a separate M1.4 instruction authorizes the device test, the concrete Windows command is:

```powershell
& 'C:\local-tools\platform-tools\fastboot.exe' boot 'C:\polaris-project\artifacts\m1.3b\boot-m1.3b-firstboot.img'
```

This requests a RAM temporary boot. Current bootloader acceptance remains untested.
The host tool is fastboot 35.0.2-12147458 and advertises `boot KERNEL [RAMDISK [SECOND]]`.
Only `--version` and `--help` were executed in M1.3B.

Before executing the future test, verify the artifact against SHA256SUMS and confirm
that the user has a known manual way to return this particular phone to Fastboot.
That recovery procedure has not been validated by this offline stage. Do not treat
black-screen behavior or a host-side `boot` option as proof of recoverability or acceptance.

## Candidate

- Image: `artifacts/m1.3b/boot-m1.3b-firstboot.img`
- Size: 13,918,208 bytes
- SHA-256: `361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3`
- Kernel release: `7.1.0-rc1-sdm845-g85f1df2a4ec7`
- Cmdline: `rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0`
- Android header v1, 4096-byte pages; kernel includes appended Polaris DTB.
- Primary observation: ConfigFS CDC ACM, one `acm.usb0`, no other USB function.
- Fixed module order: libcomposite, u_serial, usb_f_acm.
- Temporary development descriptors: VID 18d1, PID d001; MIX2S-M1 / Linux Rescue ACM / polaris-m1.

## Safety

The plan permits no persistent partition write. Never fall back to any of:

```text
fastboot flash boot
fastboot flash recovery
erase
format
```

If the RAM boot request returns `unsupported`, `not allowed`, or `FAILED`, stop and
preserve the exact output. Do not retry using flash or change partitions, slots,
bootloader lock state, vbmeta, or dtbo. Redact the physical device serial in shared reports.

The initramfs mounts only proc, sysfs, devtmpfs, devpts, and configfs. It does not
mount UFS/userdata/system/vendor, configure networking, or automatically reboot.
No mass-storage, network, FunctionFS, MTP, or ADB gadget is created.

## Expected success evidence

1. A new Windows CDC ACM COM port appears. Record its COM number and hardware identity.
2. Opening that COM port shows `MIX2S M1.3B USB RESCUE`.
3. `uname -a` reports the target kernel.
4. `cat /proc/cmdline` shows the effective runtime cmdline; compare with the image cmdline.
5. `ls /sys/class/block` lists detected storage without mounting it.
6. `dmesg` provides kernel evidence. Also collect `cat /run/usb-debug.log` and `lsmod`.

Use a serial terminal without hardware flow control; 115200 8N1 is a conventional
host setting for this ACM terminal, not a physical UART baud-rate requirement.
Exit from the shell should lead to another USB shell after approximately one second.
Actual Windows driver binding, terminal interaction, disconnect/reconnect behavior,
and device enumeration are not established by the offline tests.

## Secondary evidence

Current VT, VT_CONSOLE, FRAMEBUFFER_CONSOLE, DRM_MSM and DRM_FBDEV_EMULATION are built in.
`console=tty0` allows a possible screen console, but a working panel/fbcon is not a
success requirement. UART9 remains an optional future physical-debug path. No UART
console or earlycon parameter is included.

## Failure observation

Record all of the following without writing or automatically retrying:

- The boot command fails: save its complete original output.
- The phone immediately returns to Fastboot: record timing and visible state.
- The phone is black and no ACM appears: record elapsed time and Windows USB observations.
- Windows USB repeatedly connects/disconnects: record identity and timing.

Stop at the failure and report evidence. No automatic reboot, flash, erase, format,
driver installation, or transition to EDL is part of this plan.

USB is observable only after the kernel reaches `/init`, the UDC probes, modules load,
and gadget binding succeeds. No ACM does not locate the failure by itself and does not
prove the kernel never ran. UDC discovery and ttyGS0 creation each wait at most about
10 seconds; binding is attempted once. USB failure leaves the console/PID1 loop alive.

## Offline evidence

See `artifacts/m1.3b/boot-m1.3b-parameters.txt`, `usb-modules.txt`, `SHA256SUMS`, and
`logs/m1.3b-firstboot-build.log`. Eight host-side mocked shell cases check control flow
only; no ARM64 execution, real module loading, or USB enumeration was performed.
