import hashlib,pathlib,zipfile
o=pathlib.Path('/mnt/c/polaris-project/artifacts/M1.7C-NETWORK-N5C')
phases=['rescue','nfs','switchroot','arch_probe','stage','setup','stability']
files=[o/'README.md',o/'SHA256SUMS',o/'handoff.ps1']
files+=sorted((o/'payload').iterdir())
for name in phases:files += [o/(name+'.json'),o/(name+'.ps1')]
manifest=o/'PACKAGE_SHA256SUMS'
manifest.write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(o).as_posix()+'\n' for f in files))
for row in manifest.read_text().splitlines():
    h,n=row.split('  ',1);assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h
archive=o/'n5c-reviewed-runtime-package.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[manifest]:z.write(f,f.relative_to(o))
print('Package entries='+str(len(files)+1))
print('ZIP_SHA256='+hashlib.sha256(archive.read_bytes()).hexdigest())
