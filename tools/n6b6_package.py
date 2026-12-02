from pathlib import Path
import gzip, hashlib, json, stat, subprocess, struct
project=Path('/mnt/c/polaris-project')
old=project/'artifacts/N6-B5-PANEL-PREPARE-ORDER'
out=project/'artifacts/N6-B6-FIRMWARE-TOOLS'
out.mkdir(exist_ok=True)
fw=project/'artifacts/N6-GPU-FIRMWARE-STAGING/verified'
records=json.loads((fw/'provenance.json').read_text())
for r in records:
    assert hashlib.sha256((fw/r['path']).read_bytes()).hexdigest()==r['sha256']
raw=gzip.decompress((old/'rescue-initramfs-m1.3b.cpio.gz').read_bytes())
pos=0; names=set()
while True:
    start=pos
    assert raw[pos:pos+6] in (b'070701',b'070702')
    vals=[int(raw[pos+6+8*i:pos+14+8*i],16) for i in range(13)]
    size,ns=vals[6],vals[11]
    name=raw[pos+110:pos+110+ns-1].decode()
    pos=(pos+110+ns+3)&~3
    pos=(pos+size+3)&~3
    if name=='TRAILER!!!': break
    names.add(name.removeprefix('./'))
payload=bytearray(raw[:start]); additions=[]
def add(name,data,mode):
    assert name not in names
    fields=[100000+len(additions),mode,0,0,1,0,len(data),0,0,0,0,len(name.encode())+1,0]
    entry=b'070701'+b''.join(f'{v:08x}'.encode() for v in fields)+name.encode()+b'\0'
    entry+=b'\0'*((-len(entry))%4)+data
    entry+=b'\0'*((-len(entry))%4)
    payload.extend(entry)
    additions.append(dict(path=name,size=len(data),sha256=hashlib.sha256(data).hexdigest(),mode=oct(mode)))
    names.add(name)
def file(name,data,executable=False):
    for parent in reversed(Path(name).parents):
        s=str(parent)
        if s!='.' and s not in names: add(s,b'',stat.S_IFDIR|0o755)
    add(name,data,stat.S_IFREG|(0o755 if executable else 0o644))
for r in records:
    dest='lib/firmware/'+r['path'] if r['path'].startswith('qcom/') else 'usr/share/n6-firmware/'+r['path']
    file(dest,(fw/r['path']).read_bytes())
file('usr/share/n6-firmware/provenance.json',(fw/'provenance.json').read_bytes())
gpu=project/'artifacts/N6-GPU-TEST-STAGING/n6_gpu_probe-aarch64'
assert hashlib.sha256(gpu.read_bytes()).hexdigest()=='3604ee2a58f64f1a3120099f659cee51f2a362807c74e9d7c004429d03c8d68e'
file('bin/n6-gpu-probe',gpu.read_bytes(),True)
file('bin/n6-fb-pattern',(project/'artifacts/N6-DISPLAY-TEST-STAGING/fb-pattern').read_bytes(),True)
add('TRAILER!!!',b'',0)
payload+=b'\0'*((-len(payload))%512)
ramdisk=out/'initramfs-b6.cpio.gz'
ramdisk.write_bytes(gzip.compress(bytes(payload),compresslevel=9,mtime=0))
assert gzip.decompress(ramdisk.read_bytes()).startswith(raw[:start])
(out/'additions.json').write_text(json.dumps(additions,indent=2)+'\n')
mk=Path('/home/project-user/mix2s-steamos-build/bootimg/m1.3a/tools/mkbootimg')
image=out/'boot-n6b6.img'
subprocess.run(['python3',str(mk/'mkbootimg.py'),'--kernel',str(old/'Image.gz-dtb'),'--ramdisk',str(ramdisk),'--header_version','1','--base','0','--kernel_offset','0x8000','--ramdisk_offset','0x01000000','--second_offset','0','--tags_offset','0x100','--pagesize','4096','--cmdline','rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0','--output',str(image)],check=True)
u=subprocess.run(['python3',str(mk/'unpack_bootimg.py'),'--boot_img',str(image),'--out',str(out/'unpack-review')],capture_output=True,text=True,check=True)
(out/'unpack-review.txt').write_text(u.stdout)
assert (out/'unpack-review/kernel').read_bytes()==(old/'Image.gz-dtb').read_bytes()
assert (out/'unpack-review/ramdisk').read_bytes()==ramdisk.read_bytes()
assert image.stat().st_size<16*1024*1024
review=dict(image=image.name,size=image.stat().st_size,sha256=hashlib.sha256(image.read_bytes()).hexdigest(),checks='PASS: original initramfs entries unchanged; additions only; B5 kernel+DTB unchanged; unpack compare; gzip integrity; size ceiling',variable='Firmware availability. Test binaries installed but not auto-executed; init is unchanged.',provenance=str(fw/'provenance.json'))
(out/'artifact-review.json').write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps(review,indent=2))
