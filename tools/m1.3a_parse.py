#!/usr/bin/env python3
import hashlib
import struct
import sys
from pathlib import Path


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


image = Path(sys.argv[1])
data = image.read_bytes()
fields = struct.unpack_from('<8s10I16s512s32s1024sIQI', data, 0)
(
    magic,
    kernel_size,
    kernel_addr,
    ramdisk_size,
    ramdisk_addr,
    second_size,
    second_addr,
    tags_addr,
    page_size,
    header_version,
    os_version,
    board,
    cmdline,
    image_id,
    extra_cmdline,
    recovery_dtbo_size,
    recovery_dtbo_offset,
    header_size,
) = fields

kernel_start = page_size
kernel_padded_end = kernel_start + ((kernel_size + page_size - 1) // page_size) * page_size
ramdisk_start = kernel_padded_end
ramdisk_padded_end = ramdisk_start + ((ramdisk_size + page_size - 1) // page_size) * page_size

print(f'magic={magic.decode("ascii")}')
print(f'kernel_size={kernel_size}')
print(f'kernel_addr=0x{kernel_addr:08x}')
print(f'ramdisk_size={ramdisk_size}')
print(f'ramdisk_addr=0x{ramdisk_addr:08x}')
print(f'second_size={second_size}')
print(f'second_addr=0x{second_addr:08x}')
print(f'tags_addr=0x{tags_addr:08x}')
print(f'page_size={page_size}')
print(f'header_version={header_version}')
print(f'header_size={header_size}')
print(f'cmdline={cmdline.split(bytes([0]), 1)[0].decode("ascii")}')
print(f'recovery_dtbo_size={recovery_dtbo_size}')
print(f'recovery_dtbo_offset=0x{recovery_dtbo_offset:016x}')
print(f'kernel_start={kernel_start}')
print(f'kernel_padded_end={kernel_padded_end}')
print(f'ramdisk_start={ramdisk_start}')
print(f'ramdisk_padded_end={ramdisk_padded_end}')
print(f'file_size={len(data)}')
print(f'kernel_padding_zero={set(data[kernel_start + kernel_size:kernel_padded_end]) == {0}}')
print(f'ramdisk_padding_zero={set(data[ramdisk_start + ramdisk_size:ramdisk_padded_end]) == {0}}')
print(f'avb_footer_magic_present={bytes([65, 86, 66, 102]) in data}')
print(f'kernel_payload_sha256={sha256(data[kernel_start:kernel_start + kernel_size])}')
print(f'ramdisk_payload_sha256={sha256(data[ramdisk_start:ramdisk_start + ramdisk_size])}')

assert magic == b'ANDROID!'
assert header_version == 1
assert header_size == 1648
assert page_size == 4096
assert kernel_size == 12098320
assert ramdisk_size == 1181910
assert second_size == 0 and second_addr == 0
assert recovery_dtbo_size == 0 and recovery_dtbo_offset == 0
assert len(data) == ramdisk_padded_end
