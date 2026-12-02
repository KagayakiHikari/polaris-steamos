#!/usr/bin/env python3
"""Build and audit the M1.6F-B 1 GiB decompressed-output control."""
from __future__ import annotations
import hashlib, json, lzma, shutil, struct, subprocess
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6f-b'
DEST = PROJECT / 'artifacts/M1.6F-B'
TREE = BASE / 'src/sdm845-mainline-linux'
GEN = TREE / 'usr/gen_init_cpio'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
MKDIR = BASE / 'bootimg/m1.3a/tools/mkbootimg'
MKBOOT = MKDIR / 'mkbootimg.py'
COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
GEN_SHA = 'e18916cd9f57843f54bad446eab80c20ff8b7d2007bf760f425e9f63ba6d2ea8'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
RH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
MKH = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
LARGE = 1073741824
EXPECTED = 1073742336
CHUNK = 4 * 1024 * 1024

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(CHUNK):
            h.update(block)
    return h.hexdigest()

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

def align(n):
    return (n + 3) // 4 * 4

def parse_header(path):
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size','kernel_addr','ramdisk_size','ramdisk_addr','second_size',
             'second_addr','tags_addr','page_size','version','os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576].split(b'\0',1)[0] +
                    raw[608:1632].split(b'\0',1)[0]).decode()
    h['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    return h

def extract(path, offset, size, out):
    with path.open('rb') as src, out.open('wb') as dst:
        src.seek(offset)
        left = size
        while left:
            b = src.read(min(left, CHUNK))
            assert b
            dst.write(b)
            left -= len(b)

class NewcAudit:
    def __init__(self):
        self.sha = hashlib.sha256()
        self.total = 0
        self.buf = bytearray()
        self.state = 'header'
        self.name_buf = bytearray()
        self.name_need = 0
        self.data_left = 0
        self.data_size = 0
        self.data_zero = True
        self.pad_left = 0
        self.entries = []
        self.trailer = False
        self.large_ok = False

    def feed(self, data):
        if not data:
            return
        self.sha.update(data)
        self.total += len(data)
        self.buf.extend(data)
        while self.buf:
            if self.state == 'trailing':
                assert not any(self.buf), 'non-zero bytes after TRAILER!!!'
                self.buf.clear()
                return
            if self.state == 'header':
                if len(self.buf) < 110:
                    return
                hdr = bytes(self.buf[:110])
                del self.buf[:110]
                assert hdr[:6] == b'070701', hdr[:6]
                fields = [int(hdr[6+i*8:14+i*8], 16) for i in range(13)]
                self.mode, self.uid, self.gid = fields[1], fields[2], fields[3]
                self.data_left = fields[6]
                self.data_size = self.data_left
                self.name_need = fields[11]
                assert self.name_need >= 1
                self.name_buf.clear()
                self.state = 'name'
            elif self.state == 'name':
                n = min(self.name_need - len(self.name_buf), len(self.buf))
                self.name_buf.extend(self.buf[:n])
                del self.buf[:n]
                if len(self.name_buf) < self.name_need:
                    return
                assert self.name_buf[-1] == 0
                self.name = bytes(self.name_buf[:-1]).decode()
                self.pad_left = align(110 + self.name_need) - (110 + self.name_need)
                self.state = 'namepad'
            elif self.state == 'namepad':
                n = min(self.pad_left, len(self.buf))
                assert self.buf[:n] == bytes(n)
                del self.buf[:n]
                self.pad_left -= n
                if self.pad_left:
                    return
                self.data_zero = True
                self.state = 'data'
            elif self.state == 'data':
                n = min(self.data_left, len(self.buf))
                if n:
                    if any(self.buf[:n]):
                        self.data_zero = False
                    del self.buf[:n]
                    self.data_left -= n
                if self.data_left:
                    return
                self.entries.append({'name': self.name, 'size': self.data_size,
                                     'mode': self.mode, 'uid': self.uid, 'gid': self.gid,
                                     'zero': self.data_zero})
                if self.name in ('/largecontrol.bin', 'largecontrol.bin'):
                    assert self.data_size == LARGE
                    assert self.mode & 0o7777 == 0o400
                    assert self.uid == 0 and self.gid == 0 and self.data_zero
                    self.large_ok = True
                self.pad_left = align(self.data_size) - self.data_size
                self.state = 'datapad'
            elif self.state == 'datapad':
                n = min(self.pad_left, len(self.buf))
                assert self.buf[:n] == bytes(n)
                del self.buf[:n]
                self.pad_left -= n
                if self.pad_left:
                    return
                if self.entries[-1]['name'] == 'TRAILER!!!':
                    self.trailer = True
                    self.state = 'trailing'
                else:
                    self.state = 'header'

    def finish(self):
        assert self.trailer and self.large_ok
        assert self.entries[-1]['name'] == 'TRAILER!!!'
        return {'size': self.total, 'sha256': self.sha.hexdigest(),
                'entries': self.entries, 'large_ok': self.large_ok}

def audit_file(path):
    a = NewcAudit()
    with path.open('rb') as f:
        while block := f.read(CHUNK):
            a.feed(block)
    return a.finish()

def audit_xz(path):
    p = subprocess.Popen(['xz','-d','-c',str(path)], stdout=subprocess.PIPE)
    a = NewcAudit()
    while block := p.stdout.read(CHUNK):
        a.feed(block)
    assert p.wait() == 0
    result = a.finish()
    return result

def audit_combined(data):
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    a = NewcAudit()
    pos = 0
    consumed = None
    while pos < len(data) and not dec.eof:
        end = min(pos + 65536, len(data))
        piece = data[pos:end]
        first = True
        while True:
            out = dec.decompress(piece if first else b'', max_length=CHUNK)
            first = False
            a.feed(out)
            if dec.eof:
                consumed = end - len(dec.unused_data)
                break
            if dec.needs_input:
                break
        pos = end
    assert consumed is not None
    return a.finish(), consumed

def capture(args):
    return subprocess.run(args, check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout

assert not STAGE.exists(), 'Refusing to overwrite M1.6F-B staging'
assert not DEST.exists(), 'Refusing to overwrite M1.6F-B artifacts'
assert GEN.is_file() and sha(GEN) == GEN_SHA
assert KERNEL.is_file() and KERNEL.stat().st_size == 12098320 and sha(KERNEL) == KH
assert RESCUE.is_file() and RESCUE.stat().st_size == 1810674 and sha(RESCUE) == RH
assert MKBOOT.is_file() and sha(MKBOOT) == MKH
assert subprocess.check_output(['git','-C',str(TREE),'rev-parse','HEAD'], text=True).strip() == COMMIT

STAGE.mkdir(parents=True)
source = STAGE / 'largecontrol.bin'
cfg = STAGE / 'gen_init_cpio.list'
cpio = STAGE / 'largecontrol-1g-newc.cpio'
cfg.write_text(f'file /largecontrol.bin {source} 0400 0 0\n')
with source.open('wb') as f:
    f.truncate(LARGE)
assert source.stat().st_size == LARGE
assert source.stat().st_blocks * 512 < 1024 * 1024

with cpio.open('wb') as out:
    subprocess.run([str(GEN), str(cfg)], check=True, stdout=out)
assert cpio.stat().st_size == EXPECTED
cpio_audit = audit_file(cpio)
assert cpio_audit['size'] == EXPECTED and cpio_audit['large_ok']
cpio_sha = cpio_audit['sha256']

xz = STAGE / 'largecontrol-1g-newc-crc32.xz'
with xz.open('wb') as out:
    subprocess.run(['xz','-6','--threads=0','--block-size=24MiB',
                    '--check=crc32','-c',str(cpio)], check=True, stdout=out)
xz_bytes = xz.read_bytes()
assert xz_bytes[:6] == bytes.fromhex('fd377a585a00') and xz_bytes[7] == 1
assert capture(['xz','-t',str(xz)]) == ''
xz_list = capture(['xz','--list','--verbose',str(xz)])
assert '1073742336 B' in xz_list
assert 'Check:             CRC32' in xz_list
decomp_audit = audit_xz(xz)
assert decomp_audit['size'] == EXPECTED and decomp_audit['sha256'] == cpio_sha
assert decomp_audit['large_ok']

rescue = RESCUE.read_bytes()
ramdisk = STAGE / 'ramdisk-m1.6f-b-xz-1g-output-stress.bin'
ramdisk.write_bytes(xz_bytes + rescue)
combined = ramdisk.read_bytes()
rescue_offset = len(xz_bytes)
assert combined[rescue_offset:rescue_offset+2] == b'\x1f\x8b'
combined_audit, consumed = audit_combined(combined)
assert consumed == rescue_offset and combined_audit['size'] == EXPECTED
assert sha_bytes(combined[consumed:]) == RH
rescue_check = STAGE / 'rescue-check.gz'
rescue_check.write_bytes(combined[consumed:])
assert capture(['gzip','-t',str(rescue_check)]) == ''

image = STAGE / 'boot-m1.6f-b-xz-1g-output-stress.img'
subprocess.run(['python3',str(MKBOOT),'--kernel',str(KERNEL),'--ramdisk',str(ramdisk),
                '--header_version','1','--base','0','--kernel_offset','0x8000',
                '--ramdisk_offset','0x01000000','--second_offset','0',
                '--tags_offset','0x100','--pagesize','4096','--cmdline',CMD,
                '--output',str(image)], check=True)
h = parse_header(image)
assert h['version'] == 1 and h['page_size'] == 4096 and h['header_size'] == 1648
assert h['kernel_size'] == 12098320 and h['ramdisk_size'] == len(combined)
assert h['ramdisk_addr'] == 0x01000000 and h['cmdline'] == CMD and h['second_size'] == 0
ko = h['page_size']
ro = ko + ((h['kernel_size'] + h['page_size'] - 1) // h['page_size']) * h['page_size']
ek = STAGE / 'extracted-kernel'
er = STAGE / 'extracted-ramdisk'
extract(image, ko, h['kernel_size'], ek)
extract(image, ro, h['ramdisk_size'], er)
assert sha(ek) == KH and sha(er) == sha(ramdisk)
extracted_audit, extracted_consumed = audit_combined(er.read_bytes())
assert extracted_consumed == rescue_offset and extracted_audit['size'] == EXPECTED

DEST.mkdir(parents=True)
shutil.copyfile(xz, DEST / xz.name)
shutil.copyfile(ramdisk, DEST / ramdisk.name)
shutil.copyfile(image, DEST / image.name)
(DEST / 'xz-list.txt').write_text(xz_list)
(DEST / 'parameters.txt').write_text('\n'.join([
    'M1.6F-B 1 GiB decompressed-output CRC32 XZ stress control', 'RAM-BOOT ONLY / DO NOT FLASH',
    f'kernel_commit={COMMIT}', f'gen_init_cpio_sha256={GEN_SHA}',
    f'largecontrol_logical_size={LARGE}', f'largecontrol_sparse_blocks={source.stat().st_blocks}',
    f'cpio_size={cpio_audit["size"]}', f'cpio_sha256={cpio_sha}',
    f'xz_size={len(xz_bytes)}', f'xz_sha256={sha(xz)}', f'xz_header={xz_bytes[:12].hex()}',
    'xz_check_id=1', 'xz_check=CRC32', 'xz_preset=6', 'xz_threads=0', 'xz_block_size=24MiB',
    f'decompressed_size={decomp_audit["size"]}', f'decompressed_sha256={decomp_audit["sha256"]}',
    f'rescue_offset={rescue_offset}', 'outer_padding=0',
    f'rescue_magic={combined[rescue_offset:rescue_offset+2].hex()}',
    f'rescue_size={len(rescue)}', f'rescue_sha256={RH}',
    f'combined_ramdisk_size={len(combined)}', f'combined_ramdisk_sha256={sha(ramdisk)}',
    'header_version=1', 'base=0x00000000', 'kernel_offset=0x00008000',
    'ramdisk_offset=0x01000000', 'tags_offset=0x00000100',
    'second_offset=0x00000000', 'page_size=4096', f'cmdline={CMD}',
    f'kernel_size={KERNEL.stat().st_size}', f'kernel_sha256={KH}',
    f'boot_size={image.stat().st_size}', f'boot_sha256={sha(image)}',
    f'mkbootimg_sha256={MKH}', 'offline_review=PASS',
]) + '\n')
report = {'classification':'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6F-B DEVICE TEST',
          'kernel_commit':COMMIT, 'gen_init_cpio_sha256':GEN_SHA,
          'largecontrol_size':LARGE, 'cpio_size':cpio_audit['size'],
          'cpio_sha256':cpio_sha, 'xz_size':len(xz_bytes), 'xz_sha256':sha(xz),
          'xz_header':xz_bytes[:12].hex(), 'xz_check_id':1, 'xz_check':'CRC32',
          'xz_block_size':'24MiB', 'xz_list':xz_list,
          'decompressed_size':decomp_audit['size'], 'decompressed_sha256':decomp_audit['sha256'],
          'xz_consumed':consumed, 'rescue_offset':rescue_offset,
          'rescue_size':len(rescue), 'rescue_sha256':RH,
          'combined_ramdisk_size':len(combined), 'combined_ramdisk_sha256':sha(ramdisk),
          'boot_size':image.stat().st_size, 'boot_sha256':sha(image),
          'kernel_sha256':KH, 'header':h, 'outer_padding':0, 'offline_review':'PASS'}
(DEST / 'audit-report.json').write_text(json.dumps(report, indent=2) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join(
    f'{sha(p)}  {p.name}' for p in [DEST / image.name, DEST / ramdisk.name, DEST / xz.name,
                                     DEST / 'parameters.txt', DEST / 'xz-list.txt',
                                     DEST / 'audit-report.json']) + '\n')
print(json.dumps({k:v for k,v in report.items() if k != 'xz_list'}, indent=2))
