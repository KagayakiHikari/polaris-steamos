import pathlib,subprocess,tempfile
from n5b_phase import OUT
text=(OUT/'payload/block-check.sh').read_text()
program=text.split("awk '",1)[1].split("' /run/n5b/block.before",1)[0]
baseline=(OUT/'payload/block.before').read_text()
with tempfile.TemporaryDirectory(prefix='n5b-block-test-') as d:
    a=pathlib.Path(d)/'before';c=pathlib.Path(d)/'after';a.write_text(baseline)
    for index,want in [(None,0),(1,1),(3,1),(5,1),(12,1),(4,0)]:
        lines=[s.split() for s in baseline.splitlines()]
        if index is not None:lines[0][index]=str(int(lines[0][index])+1)
        c.write_text('\n'.join(' '.join(row) for row in lines)+'\n')
        result=subprocess.run(['awk',program,str(a),str(c)],text=True,capture_output=True)
        assert result.returncode==want,(index,result.stdout)
print('PASS: unchanged/read-ops/read-sectors/write-ops/discard/time-only counter fixtures (6)')
