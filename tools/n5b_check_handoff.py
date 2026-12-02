import json,subprocess
from n5b_phase import OUT
commands=json.loads((OUT/'handoff-shell-commands.json').read_text())
assert len(commands)==4
for body in commands:
    subprocess.run(['bash','-n'],input=body,text=True,check=True)
print('PASS: four handoff gate/postcheck shell commands')
