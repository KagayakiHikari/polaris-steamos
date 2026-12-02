import base64,hashlib
from n5b_phase import OUT,write_phase
data=(OUT/'payload/setup.sh').read_bytes();encoded=base64.b64encode(data).decode();h=hashlib.sha256(data).hexdigest()
plan=[dict(step='50',body="printf 'N5B_RESTAGE_HEALTH\\n'",required=['N5B_RESTAGE_HEALTH'],timeout=2)]
for i,pos in enumerate(range(0,len(encoded),1500)):
    chunk=encoded[pos:pos+1500];redir='>' if i==0 else '>>'
    plan.append(dict(step=str(51+i),body=f"( set -e; printf '%s' '{chunk}' {redir} /run/n5b/setup.revised.b64; printf 'REVISED_CHUNK_OK\\n' )",required=['REVISED_CHUNK_OK'],timeout=5))
plan.append(dict(step='65',body=f"( set -e; base64 -d /run/n5b/setup.revised.b64 > /run/n5b/setup.revised.sh; printf '%s  %s\\n' '{h}' '/run/n5b/setup.revised.sh' | sha256sum -c -; mv /run/n5b/setup.revised.sh /run/n5b/setup.sh; printf 'N5B_SETUP_REVISED\\n' )",required=['/run/n5b/setup.revised.sh: OK','N5B_SETUP_REVISED'],timeout=5))
write_phase('restage_setup',plan)
(OUT/'payload-SHA256SUMS').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in sorted((OUT/'payload').iterdir())))
