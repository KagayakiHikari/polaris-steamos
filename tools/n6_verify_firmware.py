from pathlib import Path
import urllib.request, hashlib, json, base64, time

out=Path('/mnt/c/polaris-project/artifacts/N6-GPU-FIRMWARE-STAGING')
verified=out/'verified'
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=20) as r: return r.read()
        except Exception:
            if attempt==2: raise
            time.sleep(1)
root='https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware'
commit='9b858e5bb58d7bf1fc4d8818cb9100aed6d46f6a'
records=[]
for rel in ('qcom/a630_sqe.fw','qcom/a630_gmu.bin','LICENSES/LICENSE.qcom','LICENSES/NOTICE.qcom'):
    url=f'{root}/+/{commit}/{rel}?format=TEXT'
    data=base64.b64decode(get(url))
    assert data and not data.lstrip().startswith(b'<!DOCTYPE'), rel
    old=(out/rel).read_bytes() if (out/rel).exists() else b''
    dest=verified/rel
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
    records.append(dict(path=rel,url=url,commit=commit,size=len(data),sha256=hashlib.sha256(data).hexdigest(),matches_unverified_staging=(old==data),license='LICENSES/LICENSE.qcom + LICENSES/NOTICE.qcom'))
zapcommit='d88ffb2ee182d07567bf280fc4a8493f975ae977'
url=f'https://raw.githubusercontent.com/MollySophia/firmware-xiaomi-polaris/{zapcommit}/lib/firmware/qcom/sdm845/polaris/a630_zap.mbn'
data=get(url)
rel='qcom/sdm845/Xiaomi/polaris/a630_zap.mbn'
assert data[:4]==b'\x7fELF' and len(data)==14256
dest=verified/rel
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_bytes(data)
records.append(dict(path=rel,url=url,commit=zapcommit,size=len(data),sha256=hashlib.sha256(data).hexdigest(),license='proprietary (postmarketOS recipe)',mapping='Unmodified Polaris blob; pathname adapted to frozen DTS; no generic SDM845 substitution'))
(verified/'provenance.json').write_text(json.dumps(records,indent=2)+'\n')
(verified/'SHA256SUMS').write_text(''.join(f'{r["sha256"]}  {r["path"]}\n' for r in records))
print(json.dumps(records,indent=2))
