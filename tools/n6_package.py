"""Package a reviewed N6 kernel with frozen B3 DTB/config/rescue assumptions."""
from pathlib import Path
import sys, subprocess, hashlib, gzip, shutil, struct, json

phase, directory = sys.argv[1:3]
assert phase in ('B4', 'B5', 'B6')
base=Path('/home/project-user/mix2s-steamos-build')
project=Path('/mnt/c/polaris-project')
build_phase=sys.argv[3] if len(sys.argv)>3 else phase
assert build_phase in ('B4','B5','B6')
build=base/f'build/kernel-7.1-polaris-N6-{build_phase}'
out=project/'artifacts'/directory
frozen=project/'artifacts/N6-B3-QMP-COMBO-BUILTIN'
out.mkdir(parents=True, exist_ok=True)
assert (build/'include/config/kernel.release').read_text().strip()=='7.1.0-rc1-sdm845-g85f1df2a4ec7'
assert (build/'.config').read_bytes()==(frozen/'kernel.config').read_bytes(), 'CONFIG_CHANGED'
for source,dest in [(build/'arch/arm64/boot/Image.gz', 'kernel-Image.gz'),
 (build/'arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dtb','sdm845-xiaomi-polaris.dtb'),
 (frozen/'rescue-initramfs-m1.3b.cpio.gz','rescue-initramfs-m1.3b.cpio.gz'),
 (build/'.config','kernel.config')]:
    shutil.copyfile(source,out/dest)
assert (out/'sdm845-xiaomi-polaris.dtb').read_bytes()==(frozen/'sdm845-xiaomi-polaris.dtb').read_bytes()
for name in ('kernel-Image.gz','rescue-initramfs-m1.3b.cpio.gz'):
    gzip.decompress((out/name).read_bytes())
(out/'Image.gz-dtb').write_bytes((out/'kernel-Image.gz').read_bytes()+(out/'sdm845-xiaomi-polaris.dtb').read_bytes())
image=out/f'boot-n6{phase.lower()}.img'
mk=base/'bootimg/m1.3a/tools/mkbootimg'
cmdline='rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
subprocess.run(['python3',str(mk/'mkbootimg.py'),'--kernel',str(out/'Image.gz-dtb'),'--ramdisk',str(out/'rescue-initramfs-m1.3b.cpio.gz'),
 '--header_version','1','--base','0','--kernel_offset','0x8000','--ramdisk_offset','0x01000000','--second_offset','0','--tags_offset','0x100','--pagesize','4096','--cmdline',cmdline,'--output',str(image)],check=True)
unpack=subprocess.run(['python3',str(mk/'unpack_bootimg.py'),'--boot_img',str(image),'--out',str(out/'unpack-review')],check=True,capture_output=True,text=True)
(out/'unpack-review.txt').write_text(unpack.stdout)
assert (out/'unpack-review/kernel').read_bytes()==(out/'Image.gz-dtb').read_bytes()
assert (out/'unpack-review/ramdisk').read_bytes()==(frozen/'rescue-initramfs-m1.3b.cpio.gz').read_bytes()
b=image.read_bytes()
assert b[:8]==b'ANDROID!' and len(b)<16*1024*1024
fields=struct.unpack_from('<10I',b,8)
assert fields[1]==0x8000 and fields[3]==0x01000000 and fields[4]==0 and fields[6]==0x100 and fields[7]==4096 and fields[8]==1
assert b[64:576].split(b'\0')[0].decode()==cmdline
names=['kernel-Image.gz','sdm845-xiaomi-polaris.dtb','rescue-initramfs-m1.3b.cpio.gz','Image.gz-dtb','kernel.config',image.name]
digests={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in names}
(out/'SHA256SUMS').write_text(''.join(f'{h}  {n}\n' for n,h in digests.items()))
review={'phase':phase,'offline_package_checks':'PASS','image':image.name,'size':len(b),'sha256':digests[image.name],
 'unchanged_from_B3':['config','DTB','rescue ramdisk','cmdline','header geometry','release'],
 'source_review':'Review phase-specific source patch separately before boot', 'device_policy':'RAM_ONLY'}
(out/'artifact-review.json').write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps(review,indent=2))
