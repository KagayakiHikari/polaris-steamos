# WSL build environment

## Final memory configuration

```text
Host physical RAM: approximately 32 GiB
WSL distribution: Ubuntu-24.04
WSL version: 2
WSL kernel: 6.18.33.2-microsoft-standard-WSL2
WSL RAM limit: 24 GiB

ZRAM device: /dev/zram0
ZRAM logical size: 32 GiB (34359738368 bytes)
Compression: lzo-rle
Swap priority: 1000
Disk-backed WSL swap: disabled
ZRAM writeback/backing device: none
Persistence: verified
Purpose: compressed memory-pressure buffer for project builds
```

## Configuration and service

The previous failed generator configuration was moved aside as:

```text
/etc/systemd/zram-generator.conf.m1.6a-failed
```

The Ubuntu `systemd-zram-generator` package remains installed, but it is not used to manage this WSL zram device because the generator skips the current `wsl` virtual environment.

Persistent setup is provided by:

```text
/usr/local/sbin/mix2s-zram-setup
/etc/systemd/system/mix2s-zram.service
```

The helper loads `zram`, verifies or safely resets only an inactive `/dev/zram0`, requires `lzo-rle`, sets exactly 32 GiB, formats it as swap, and activates priority 1000. It rejects configured backing/writeback devices and never downgrades the requested size after an allocation failure.

The service is enabled and verified after a full `wsl.exe --shutdown` restart.

## Verification

```text
MemTotal: 24608408 kB
MemAvailable: approximately 22 GiB after restart
Swap: /dev/zram0, 32 GiB, used 0 B, priority 1000
disksize: 34359738368
algorithm: [lzo-rle] lzo
backing_dev: absent
mm_stat at idle: DATA=4096, COMPR=74, TOTAL=12288
service: active (exited), enabled, status=0/SUCCESS
```

The existing WSL disk swap is not active. No stress test, large allocation, OOM test, writeback device, Windows pagefile change, `.wslconfig` field other than `memory`/`swap`, project-kernel change, or phone operation was performed.

**32 GiB ZRAM is logical compressed-swap capacity. It is not 32 GiB of additional physical RAM.**

