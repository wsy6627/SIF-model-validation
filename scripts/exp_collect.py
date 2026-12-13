from pathlib import Path as P
import json,hashlib,shutil
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
records={}
for arm in plan['arms']:
    batches=[]
    for r in range(1,7):
        src=P('bench')/arm/str(r)
        hashes={p.name:sha(p) for p in src.glob('*.bin')}
        batches.append(hashes)
        if hashes and (r==1 or hashes!=batches[0]):
            shutil.copytree(src,ev/arm/str(r))
    records[arm]=batches
(ev/'repeat.json').write_text(json.dumps(records,indent=1))
with (ev/'SHA256SUMS').open('w',encoding='utf8',newline='\n') as g:
    for p in sorted(ev.rglob('*')):
        if p.is_file() and p.name!='SHA256SUMS':g.write(sha(p)+'  '+p.relative_to(ev).as_posix()+'\n')
for arm,batches in records.items():
    assert len(batches[0])==23 and all(b==batches[0] for b in batches),arm
