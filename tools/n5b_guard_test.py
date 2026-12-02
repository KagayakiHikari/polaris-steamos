import base64,pathlib,subprocess
from n5b_phase import OUT,write_phase
guard=(OUT/'cmdline-guard.awk').read_text()
fixtures=[('root=/dev/dm-0 dm="1 vroot none ro 1,0 123 verity 1 HASHSECRET"',0),('dm="1 a 1" 1',1),('systemd.unit=SECRET androidboot.serialno=SECRET',1),('rd.systemd.gpt_auto=0',1),('root=/dev/dm-0 console=tty0',0),('dm="broken',2)]
for inp,want in fixtures:
    p=subprocess.run(['awk','-v','enforce=1',guard],input=inp,text=True,capture_output=True)
    assert p.returncode==want,(inp,p.stdout,p.returncode)
    assert 'SECRET' not in p.stdout
print('6 quoted-token/guard privacy fixtures PASS')
encoded=base64.b64encode(guard.encode()).decode()
body="awk -v enforce=0 \"$(printf '%s' '"+encoded+"' | base64 -d)\" /proc/cmdline"
probe=subprocess.run(['bash','-c',body.replace('/proc/cmdline','/dev/stdin')],input=fixtures[0][0],text=True,capture_output=True,check=True)
assert probe.stdout.strip()=='CMDLINE_OVERRIDE_COUNT=0',probe.stdout
print('Exact transmitted command fixture PASS')
write_phase('quoted_diag',[dict(step='47',body=body,timeout=5,required=['CMDLINE_OVERRIDE_COUNT='])])
