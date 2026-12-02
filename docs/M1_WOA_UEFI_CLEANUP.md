# M1.5C — WOA / UEFI residue investigation

Date: 2026-09-17

## Device verification

- Fastboot executable: `C:\local-tools\platform-tools\fastboot.exe`
- Exactly one fastboot device detected; serial intentionally omitted from this document.
- `product`: `polaris`
- `unlocked`: `yes`
- `secure`: `yes`
- Rescue image: `artifacts/m1.3b/boot-m1.3b-firstboot.img`
- Rescue image size: `13,918,208` bytes
- Rescue image SHA-256: `361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3`
- The single authorized `fastboot boot` returned `OKAY` for sending and booting.
- USB rescue endpoint: `VID_18D1&PID_D001`, `COM3`
- Rescue kernel: `7.1.0-rc1-sdm845-g85f1df2a4ec7`

## WOA partition inventory

The inventory was read from `/sys/class/block` on the running rescue kernel. The six block disks all resolve below the same Qualcomm UFS controller and report model `THGAF4G9N4LBAIRB`:

| UFS LUN | Size in 512-byte sectors |
|---|---:|
| `sda` | `115359744` |
| `sdb` | `16384` |
| `sdc` | `16384` |
| `sdd` | `65536` |
| `sde` | `9437184` |
| `sdf` | `65536` |

Relevant real partition mappings:

| PARTNAME | Node | Size in sectors | Interpretation |
|---|---|---:|---|
| `logfs` | `/dev/sda10` | `16384` | FAT; inspected read-only |
| `recovery` | `/dev/sda19` | `131072` | Recorded only |
| `userdata` | `/dev/sda21` | `112213976` | Not modified |
| `devcfg_a` / `devcfg_b` | `/dev/sde12`, `/dev/sde13` | `512` each | Not modified |
| `vbmeta` | `/dev/sde8` | `256` | Not modified |
| `dtbo` | `/dev/sde37` | `16384` | Not modified |
| `boot` | `/dev/sde45` | `131072` | 64 MiB; inspected only below |
| `vendor` | `/dev/sde47` | `2097152` | Not modified |
| `system` | `/dev/sde48` | `6291456` | Not modified |
| `fsg` / `fsc` | `/dev/sde36`, `/dev/sdf1` | — | Not modified |
| `modemst1` / `modemst2` | `/dev/sdf6`, `/dev/sdf7` | — | Not modified |

No actual partition named `esp`, `pe`, `win`, or `windows` was present. Partition numbers were not inferred from online layouts.

## ESP

No `PARTNAME=esp` partition was found. No ESP was mounted or modified.

## logfs / SimpleInit

`/dev/sda10` was mounted read-only as FAT with `ro,nosuid,nodev,noexec`, then unmounted successfully.

Observed files:

```text
UefiLog0.txt
UefiLog1.txt
UefiLog2.txt
UefiLog3.txt
UefiLog4.txt
counter.txt
simpleinit.uefi.cfg
```

`simpleinit.log` was not present. The configuration read was:

```text
boot.default = "continue"
boot.second = "simple-init"
```

It contains no explicit `Windows`, `PE`, `Microsoft`, `esp`, or `win` reference. The UEFI log files were not opened because they are not necessary for the bounded classification and may contain unrelated historical data. This is not high-confidence Windows residue, so nothing was deleted.

## boot partition

The real `boot` node was `/dev/sde45`, size `131072` sectors = `67,108,864` bytes.

Only the first 64 KiB was copied to the rescue RAM file `/run/boot-head.bin` with BusyBox `dd`. No other boot bytes were read.

- First-64-KiB SHA-256: `e2fcf170fd338100deea9998021bede405c695cc9317d5203f9eb5e4c2098f0b`
- `ANDROID!`: present
- `EDK`: absent
- `UEFI`: absent
- `SimpleInit`: absent
- `Renegade`: absent
- `Windows`: absent
- `Microsoft`: absent

The `ANDROID!` magic alone is insufficient to distinguish a normal Android boot image from an Android-wrapped EDK2/UEFI payload. Therefore persistent UEFI in `boot` is not confirmed and is not safely ruled out by this bounded read.

## Cleanup actions

None. No high-confidence Windows/WOA residue was identified.

No ESP or logfs file was deleted. The `boot` partition was not erased.

## Write scope

```text
GPT changed: NO
userdata changed: NO
devcfg changed: NO
boot changed: NO
ESP changed: NO
logfs changed: NO
```

The only permitted device action was the one-time RAM-only `fastboot boot` of the previously verified rescue image. No filesystem was mounted read-write.

## Classification

```text
ESP residue: not present
logfs / SimpleInit Windows residue: not confirmed
persistent UEFI in boot: unresolved
classification: E — unresolved
```

Because the boot head contains only the generic Android magic and the request explicitly forbids treating that magic as decisive, this run cannot safely claim `NO PERSISTENT UEFI FOUND`.

## Readiness

```text
UEFI CLEANUP NOT COMPLETE
AMBIGUOUS RESIDUE
```

The next action requires review of the unresolved boot-image classification. No boot erase is authorized by this result.

## M1.5C boot forensic update

The rescue session remained available on `COM3`; no second `fastboot boot` was performed.

### Boot header

`/dev/sde45` was revalidated as `PARTNAME=boot`, size `131072` sectors. Exactly 4096 bytes were copied to rescue RAM as `/run/boot-header.bin`.

- Header SHA-256: `c01d46dacee7a463c2866ab1ce9c8f15e9868acace54b1e8e6ec65729e8561f1`
- Magic: `ANDROID!`
- Header version: `1`
- Header size: `1648`
- Page size: `2048`
- Kernel size: `5,935,074` bytes
- Kernel address: `0x10000000`
- Ramdisk size: `1` byte
- Ramdisk address: `0x10000000`
- Second size: `0`
- Tags address: `0x10000000`
- Kernel file offset: `2048` bytes
- Ramdisk file offset: `5,937,152` bytes
- Command line: empty

### Kernel payload

Because the kernel size was below 32 MiB, the exact `5,935,074`-byte kernel payload was copied to rescue RAM as `/run/boot-kernel-payload.bin`.

- First 1 MiB SHA-256: `b4cb8092cba456ab531f74c70a72f6f5f26175be304ad97fb7c30c5d9a6433d1`
- Complete compressed payload SHA-256: `32ce0caa70b48778e8a19118f165b7b3e7b2b82a4f0abc56593cb9275a7b3e68`
- Payload magic: gzip `1f 8b`
- `MZ` / PE start: absent
- ARM64 Linux `ARM\x64` Image magic: absent

The payload was decompressed only in rescue RAM for identification:

- Decompressed size: `6,291,456` bytes
- Decompressed SHA-256: `c754e575fe6995a646621e91ec10ab8a6d6184399cdbbc8f0f6f7cf07a1a2d0f`
- EDK2 evidence: `EDK2` and an `edk2-sdm845` build path
- UEFI evidence: `UEFI firmware (version %s built at %a on %a)`

These are strong EDK2/UEFI-specific identifiers. The payload is not a Linux kernel and is not merely classified from the generic `ANDROID!` wrapper.

### Classification update

```text
PERSISTENT WOA/UEFI CONFIRMED IN BOOT
BOOT ERASE REQUIRED
```

This confirms the location only. The boot partition was not erased or otherwise modified in M1.5C. A separate review is required before any boot-chain-changing operation.

## M1.5C3 — confirmed WOA/EDK2 removal

### Device preflight

- Exactly one fastboot device detected.
- `product=polaris`
- `unlocked=yes`
- `secure=yes`
- `partition-size:boot=0x4000000` (`67,108,864` bytes)

### Boot erase

The hard-stop target was printed as:

```text
TARGET=boot
PRODUCT=polaris
ACTION=ERASE CONFIRMED OLD WOA/EDK2 ONLY
```

The only persistent write was executed exactly once:

```text
fastboot erase boot
```

Result:

```text
Erasing 'boot' OKAY
Finished. Total time: 0.005s
exit_code=0
duration_ms=24
```

No other erase, flash, format, GPT operation, or partition operation was performed.

### Post-erase RAM rescue verification

The known rescue image was revalidated:

- Size: `13,918,208` bytes
- SHA-256: `361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3`
- One RAM-only `fastboot boot` completed with `OKAY`.
- USB rescue appeared as `VID_18D1:PID_D001`, `COM3`.
- Kernel: `7.1.0-rc1-sdm845-g85f1df2a4ec7`
- `/sys/class/block/sde45/uevent`: `DEVNAME=sde45`, `PARTNAME=boot`
- `/sys/class/block/sde45/size`: `131072` sectors

Only 64 KiB was read from `/dev/sde45` into rescue RAM. It was not written back to UFS.

- New first-64-KiB SHA-256: `de2f256064a0af797747c2b97505dc0b9f3df0de4f489eac731c23ae9ca9cc31`
- Old first-64-KiB SHA-256: `e2fcf170fd338100deea9998021bede405c695cc9317d5203f9eb5e4c2098f0b`
- Old hash match: `NO`
- `ANDROID!` after erase: `NO`
- `EDK2` after erase: `NO`
- `edk2-sdm845` after erase: `NO`
- `UEFI` / `UEFI firmware` after erase: `NO`
- `SimpleInit`, `Renegade`, `Windows`, `Microsoft` after erase: `NO`

The result demonstrates that the old boot image is no longer present as an active valid boot image in the inspected boot prefix. It does not claim forensic or physical-media secure erasure.

### M1.5C3 result

```text
WOA/UEFI BOOT RESIDUE REMOVED
READY TO RESUME M1.6C
```

M1.6C was not started automatically.
