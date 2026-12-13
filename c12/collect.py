"""Archive MATLAB data only, including failed runs."""
from pathlib import Path
import hashlib
import json
import re
import shutil

ev=Path('results')
plan=json.loads((ev/'plan.json').read_bytes())
failed=[]
for entry in plan['tests']:
    name,arm=entry['name'],entry['arm']
    d=Path('run')/name/arm
    out=ev/name/arm
    for f in ['matlab.log','snapshot.mat','roots.bin','aero.bin','optics.bin','layer-temperatures.csv']:
        if (d/f).exists():
            shutil.copyfile(d/f,out/f)
    if (d/'output').is_dir():
        shutil.copytree(d/'output',out/'output')
    log=(out/'matlab.log').read_text(errors='replace') if (out/'matlab.log').exists() else ''
    raw=list(out.glob('output/verification_run_*/'+('binary64/' if plan['mode']=='default' else '')+'fluxes.bin'))
    steps=re.findall(r'COMPLETE (\d+)',log)
    if 'C12_OK' not in log or len(raw)!=1 or len(steps)!=1 or raw[0].stat().st_size!=int(steps[0])*17*8:
        failed.append([name,arm])
if Path('reference').exists():
    shutil.copytree('reference',ev/'reference')
(ev/'failed.json').write_text(json.dumps(failed))
with (ev/'SHA256SUMS').open('x',encoding='utf8',newline='\n') as stream:
    for p in sorted(ev.rglob('*')):
        if p.is_file() and p.name!='SHA256SUMS':
            stream.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(ev).as_posix()+'\n')
print('Invalid outputs',failed)
assert not failed
