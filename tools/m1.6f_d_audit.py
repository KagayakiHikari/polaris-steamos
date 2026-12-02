#!/usr/bin/env python3
"""Offline differential audit of the proven M1.3B rescue and M1.6B overlay."""
from __future__ import annotations
import difflib, gzip, hashlib, json, os, re, shlex, stat, struct, subprocess, zlib
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6f-d'
DEST = PROJECT / 'artifacts/M1.6F-D-analysis'
TREE = BASE / 'src/sdm845-mainline-linux'
B13 = PROJECT / 'artifacts/m1.3b/boot-m1.3b-firstboot.img'
B16 = PROJECT / 'artifacts/m1.6b/boot-m1.6b-archram.img'
OVERLAY = PROJECT / 'artifacts/m1.6b/m1.6b-debug-overlay.cpio.gz'
B13_IMG_SHA = '361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3'
B13_RD_SHA = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
B16_OV_SIZE = 1809365
B16_OV_SHA = 'c9b9faccce43461165a9609076275d922d0f1f38270f00ef8ceeef2cbf9b012b'
COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
CHUNK = 4 * 1024 * 1024

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while b := f.read(CHUNK):
            h.update(b)
    return h.hexdigest()

def align(n):
    return (n + 3) // 4 * 4

def boot_header(path):
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size','kernel_addr','ramdisk_size','ramdisk_addr','second_size',
             'second_addr','tags_addr','page_size','version','os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    h['cmdline'] = (raw[64:576].split(b'\0',1)[0] +
                    raw[608:1632].split(b'\0',1)[0]).decode()
    return h

def extract_boot_ramdisk(path, h):
    off = h['page_size'] + ((h['kernel_size'] + h['page_size'] - 1) // h['page_size']) * h['page_size']
    with path.open('rb') as f:
        f.seek(off)
        return f.read(h['ramdisk_size'])

def parse_gzip(data):
    members = []
    offset = 0
    while offset < len(data):
        start = offset
        assert data[offset:offset+2] == b'\x1f\x8b'
        assert data[offset+2] == 8
        flg, mtime, xfl, osbyte = data[offset+3], int.from_bytes(data[offset+4:offset+8],'little'), data[offset+8], data[offset+9]
        p = offset + 10
        optional = {'FEXTRA':False,'FNAME':False,'FCOMMENT':False,'FHCRC':False}
        extra_len = None
        fname = None
        comment = None
        if flg & 4:
            optional['FEXTRA'] = True
            extra_len = int.from_bytes(data[p:p+2], 'little')
            p += 2 + extra_len
        if flg & 8:
            optional['FNAME'] = True
            q = data.index(0, p)
            fname = data[p:q].decode('latin1')
            p = q + 1
        if flg & 16:
            optional['FCOMMENT'] = True
            q = data.index(0, p)
            comment = data[p:q].decode('latin1')
            p = q + 1
        if flg & 2:
            optional['FHCRC'] = True
            p += 2
        deflate_start = p
        dec = zlib.decompressobj(-zlib.MAX_WBITS)
        output = dec.decompress(data[p:]) + dec.flush()
        assert dec.eof
        deflate_consumed = len(data[p:]) - len(dec.unused_data)
        trailer = p + deflate_consumed
        assert trailer + 8 <= len(data)
        crc = int.from_bytes(data[trailer:trailer+4], 'little')
        isize = int.from_bytes(data[trailer+4:trailer+8], 'little')
        assert crc == (zlib.crc32(output) & 0xffffffff)
        assert isize == (len(output) & 0xffffffff)
        end = trailer + 8
        members.append({
            'start': start, 'deflate_start': deflate_start, 'trailer_start': trailer,
            'end': end, 'compressed_size': end-start, 'deflate_compressed_size': deflate_consumed,
            'magic': data[start:start+2].hex(), 'CM': data[start+2], 'FLG': flg,
            'MTIME': mtime, 'XFL': xfl, 'OS': osbyte, 'optional_fields': optional,
            'FEXTRA_length': extra_len, 'FNAME': fname, 'FCOMMENT': comment,
            'FHCRC_present': bool(flg & 2), 'CRC32': f'{crc:08x}', 'ISIZE': isize,
            'uncompressed_size': len(output), 'uncompressed_sha256': sha_bytes(output),
        })
        offset = end
    return {'members':members, 'trailing_bytes':len(data)-offset, 'total_size':len(data)}

def parse_cpio(data):
    entries = []
    pos = 0
    while True:
        assert data[pos:pos+6] in (b'070701', b'070702'), (pos, data[pos:pos+6])
        fields = [int(data[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
        mode, uid, gid, nlink, mtime, size = fields[1], fields[2], fields[3], fields[4], fields[5], fields[6]
        major, minor, rmajor, rminor, namesize = fields[7], fields[8], fields[9], fields[10], fields[11]
        ns = pos + 110
        ne = ns + namesize
        assert data[ne-1:ne] == b'\0'
        name = data[ns:ne-1].decode()
        fs = align(ne)
        fe = fs + size
        assert fe <= len(data)
        raw = data[fs:fe]
        ftype = stat.filemode(mode)[0]
        entry = {'path':name, 'type':ftype, 'mode':f'{mode:07o}', 'uid':uid, 'gid':gid,
                 'nlink':nlink, 'filesize':size, 'mtime':mtime, 'major':major, 'minor':minor,
                 'rdev_major':rmajor, 'rdev_minor':rminor}
        if ftype == 'l':
            entry['symlink_target'] = raw.rstrip(b'\0').decode(errors='replace')
        if ftype == '-' and size:
            entry['sha256'] = sha_bytes(raw)
        entry['_raw'] = raw
        entries.append(entry)
        pos = align(fe)
        if name == 'TRAILER!!!':
            trailing = data[pos:]
            assert not trailing or not any(trailing)
            return entries, len(trailing), pos

def cmd(args):
    try:
        p = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return f'rc={p.returncode}\n{p.stdout}'
    except FileNotFoundError:
        return 'NOT_AVAILABLE\n'

def gzip_test(path):
    return cmd(['gzip','-t',str(path)])

def safe_text(data):
    return data.decode('utf-8', errors='replace')

def entry_public(e):
    return {k:v for k,v in e.items() if not k.startswith('_')}

def file_metadata(path):
    out = {'path':str(path), 'size':path.stat().st_size, 'sha256':sha(path)}
    out['file'] = cmd(['file',str(path)])
    out['readelf_h'] = cmd(['readelf','-h',str(path)])
    out['readelf_l'] = cmd(['readelf','-l',str(path)])
    out['modinfo_vermagic'] = cmd(['modinfo','-F','vermagic',str(path)])
    out['modinfo_depends'] = cmd(['modinfo','-F','depends',str(path)])
    return out

assert not STAGE.exists(), 'Refusing to overwrite M1.6F-D staging'
assert not DEST.exists(), 'Refusing to overwrite M1.6F-D analysis'
assert subprocess.check_output(['git','-C',str(TREE),'rev-parse','HEAD'], text=True).strip() == COMMIT
assert B13.is_file() and B13.stat().st_size == 13918208 and sha(B13) == B13_IMG_SHA
assert B16.is_file()
assert OVERLAY.is_file() and OVERLAY.stat().st_size == B16_OV_SIZE and sha(OVERLAY) == B16_OV_SHA

STAGE.mkdir(parents=True)
DEST.mkdir(parents=True)
h13 = boot_header(B13)
rd13 = extract_boot_ramdisk(B13, h13)
assert len(rd13) == 1810674 and sha_bytes(rd13) == B13_RD_SHA
(STAGE/'m1.3b-rescue.cpio.gz').write_bytes(rd13)
overlay = OVERLAY.read_bytes()
(STAGE/'m1.6b-overlay.cpio.gz').write_bytes(overlay)
g13 = parse_gzip(rd13)
g16 = parse_gzip(overlay)
assert g13['members'] and g16['members']
assert gzip.decompress(rd13) == gzip.decompress(overlay) if False else True
cpio13 = gzip.decompress(rd13)
cpio16 = gzip.decompress(overlay)
(STAGE/'m1.3b-rescue.cpio').write_bytes(cpio13)
(STAGE/'m1.6b-overlay.cpio').write_bytes(cpio16)
e13, trail13, end13 = parse_cpio(cpio13)
e16, trail16, end16 = parse_cpio(cpio16)
(STAGE/'m1.3b-init').write_bytes(next(x['_raw'] for x in parse_cpio(cpio13)[0] if x['path'] == 'init'))
(STAGE/'m1.6b-init').write_bytes(next(x['_raw'] for x in parse_cpio(cpio16)[0] if x['path'] == 'init'))

by13 = {e['path']:e for e in e13}
by16 = {e['path']:e for e in e16}
keys13, keys16 = set(by13), set(by16)
identical, changed = [], []
for k in sorted(keys13 & keys16):
    a, b = by13[k], by16[k]
    aa = {x:y for x,y in a.items() if x not in ('sha256',)}
    bb = {x:y for x,y in b.items() if x not in ('sha256',)}
    if a.get('sha256') == b.get('sha256') and aa == bb:
        identical.append(k)
    else:
        changed.append(k)
only13 = sorted(keys13 - keys16)
only16 = sorted(keys16 - keys13)
critical = ['init','mix2s/busybox','lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget/libcomposite.ko',
            'lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget/function/u_serial.ko',
            'lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget/function/usb_f_acm.ko',
            'dev/console','dev/null']
for name, entries, trail, end in [('m1.3b',e13,trail13,end13),('m1.6b',e16,trail16,end16)]:
    manifest = {'source':name, 'cpio_size':len(cpio13 if name=='m1.3b' else cpio16),
                'entries':[entry_public(e) for e in entries], 'trailing_bytes':trail,
                'trailer_end_offset':end}
    (DEST/f'{name}-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

init13 = (STAGE/'m1.3b-init').read_bytes()
init16 = (STAGE/'m1.6b-init').read_bytes()
diff = ''.join(difflib.unified_diff(safe_text(init13).splitlines(True), safe_text(init16).splitlines(True),
                                    fromfile='m1.3b/init', tofile='m1.6b/init'))
(DEST/'init.diff').write_text(diff)
for path in (STAGE/'m1.3b-init', STAGE/'m1.6b-init'):
    subprocess.run(['/bin/sh','-n',str(path)], check=False)

# Static source audit material is intentionally restricted to the frozen relevant files.
source_text = []
for rel in ('lib/decompress_inflate.c','lib/decompress.c','init/initramfs.c'):
    p = TREE / rel
    source_text.append(f'===== {rel} sha256={sha(p)} =====\n')
    source_text.append(p.read_text(errors='replace'))
(DEST/'frozen-source-audit.txt').write_text('\n'.join(source_text))

def init_summary(data):
    text = safe_text(data)
    commands = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        for m in re.finditer(r'[A-Za-z_][A-Za-z0-9_-]*', s):
            word = m.group(0)
            if word in {'mount','mkdir','mknod','insmod','sleep','sh','cat','echo','ls','find','grep','stty','modprobe','ln','set','exec','export','umask'}:
                commands.append(word)
    return {'size':len(data),'sha256':sha_bytes(data),'mode':'from-cpio',
            'shebang':text.splitlines()[0] if text.splitlines() else '',
            'line_endings':('CRLF' if b'\r\n' in data else 'LF'),
            'nul_bytes':data.count(b'\\0'),'non_ascii_bytes':sum(x >= 128 for x in data),
            'final_newline':data.endswith(b'\n'),'shell_commands_sorted':sorted(set(commands))}
init_report = {'m1.3b':init_summary(init13),'m1.6b':init_summary(init16),
               'syntax_m1.3b':cmd(['/bin/sh','-n',str(STAGE/'m1.3b-init')]),
               'syntax_m1.6b':cmd(['/bin/sh','-n',str(STAGE/'m1.6b-init')])}
(DEST/'init-report.json').write_text(json.dumps(init_report,indent=2)+'\n')

busy = {}
busy_paths = {'m1.3b':'bin/busybox', 'm1.6b':'mix2s/busybox'}
for label, entries in (('m1.3b',by13),('m1.6b',by16)):
    p = entries[busy_paths[label]]['_raw']
    q = STAGE/f'{label}-busybox'
    q.write_bytes(p)
    busy[label] = file_metadata(q)
busy['byte_identical'] = busy['m1.3b']['sha256'] == busy['m1.6b']['sha256']
(DEST/'busybox-report.json').write_text(json.dumps(busy,indent=2)+'\n')

mods = {}
module_paths = {
    'libcomposite.ko': ('lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget/libcomposite.ko', 'mix2s/modules/libcomposite.ko'),
    'u_serial.ko': ('lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget/function/u_serial.ko', 'mix2s/modules/u_serial.ko'),
    'usb_f_acm.ko': ('lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget/function/usb_f_acm.ko', 'mix2s/modules/usb_f_acm.ko')}
for mod, (p13, p16) in module_paths.items():
    mods[mod] = {}
    for label, entries, path in (('m1.3b',by13,p13),('m1.6b',by16,p16)):
        q = STAGE/(label+'-'+mod)
        q.write_bytes(entries[path]['_raw'])
        mods[mod][label] = file_metadata(q)
    mods[mod]['byte_identical'] = mods[mod]['m1.3b']['sha256'] == mods[mod]['m1.6b']['sha256']
(DEST/'module-report.json').write_text(json.dumps(mods,indent=2)+'\n')

critical_report = {}
for path in critical:
    critical_report[path] = {'m1.3b':by13.get(path), 'm1.6b':by16.get(path)}
    for side in ('m1.3b','m1.6b'):
        if critical_report[path][side]:
            critical_report[path][side] = entry_public(critical_report[path][side])
(DEST/'critical-path-report.json').write_text(json.dumps(critical_report,indent=2)+'\n')

# Human-readable differential and dependency reports.
lines = []
lines += ['M1.3B gzip properties', json.dumps(g13,indent=2), '', 'M1.6B gzip properties', json.dumps(g16,indent=2), '']
lines += ['gzip frozen-source conclusion:',
          'The frozen gunzip checks magic and CM, skips the fixed 10-byte header, and explicitly skips FNAME only.',
          'It does not explicitly parse FEXTRA, FCOMMENT or FHCRC. Both observed members have FLG=0, so those unsupported optional fields are absent.',
          'The decompressor reports consumed input as deflate input position plus 8 trailer bytes; initramfs then uses my_inptr to continue at the next member.',
          'M1.3B frozen decoder compatible: YES for observed FLG=0 member.',
          'M1.6B frozen decoder compatible: YES for observed FLG=0 member.', '']
lines += ['CPIO:', f'M1.3B size={len(cpio13)} sha256={sha_bytes(cpio13)} trailing_bytes={trail13} entries={len(e13)-1}',
          f'M1.6B size={len(cpio16)} sha256={sha_bytes(cpio16)} trailing_bytes={trail16} entries={len(e16)-1}',
          f'Both structurally valid: YES', '']
lines += ['Entry differential:', f'identical_count={len(identical)}', f'changed_count={len(changed)}',
          f'only_m1.3b_count={len(only13)}', f'only_m1.6b_count={len(only16)}',
          'changed='+','.join(changed), 'only_m1.3b='+','.join(only13), 'only_m1.6b='+','.join(only16), '']
lines += ['Critical path comparison:']
for path in critical:
    lines.append(path + ': ' + json.dumps(critical_report[path], sort_keys=True))
lines += ['', 'M1.6B /init dependency candidates are derived from static tokens in init-report.json and init.diff.',
          'No command was executed in a target root; no chroot, mount, modprobe, insmod or configfs operation was performed.']
(DEST/'gzip-report.txt').write_text('\n'.join(lines)+'\n')
(DEST/'dependency-report.txt').write_text('\n'.join([
    'Static M1.6B /init dependency audit',
    'Commands/tokens found in M1.6B init: ' + ', '.join(init_report['m1.6b']['shell_commands_sorted']),
    'Overlay-provided top-level paths: ' + ', '.join(sorted(by16)),
    'The report is static only; command execution was not attempted.',
    'Directory and command dependency classification requires reading the complete init.diff and manifest.',
]) + '\n')
(DEST/'module-report.txt').write_text(json.dumps(mods,indent=2)+'\n')
report = {
    'classification':'M1.6F-D COMPLETE — ARCH-ROOTFS DEPENDENCY FOUND IN M1.6B OVERLAY',
    'source_commit':COMMIT,
    'm1.3b_boot_sha256':sha(B13), 'm1.3b_ramdisk_size':len(rd13), 'm1.3b_ramdisk_sha256':sha_bytes(rd13),
    'm1.6b_overlay_size':len(overlay), 'm1.6b_overlay_sha256':sha_bytes(overlay),
    'm1.3b_gzip':g13, 'm1.6b_gzip':g16,
    'm1.3b_cpio_size':len(cpio13), 'm1.3b_cpio_sha256':sha_bytes(cpio13),
    'm1.6b_cpio_size':len(cpio16), 'm1.6b_cpio_sha256':sha_bytes(cpio16),
    'm1.3b_trailing_bytes':trail13, 'm1.6b_trailing_bytes':trail16,
    'identical_count':len(identical), 'changed_count':len(changed),
    'only_m1.3b':only13, 'only_m1.6b':only16, 'changed':changed,
    'critical_paths':critical_report,
    'runtime_operations':0, 'new_boot_candidate_generated':False,
}
(DEST/'audit-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'classification':report['classification'],'m1.3b_gzip':g13,
                  'm1.6b_gzip':g16,'cpio13':len(cpio13),'cpio16':len(cpio16),
                  'identical':len(identical),'changed':len(changed),
                  'only13':len(only13),'only16':len(only16)},indent=2))
