from pathlib import Path as P
import hashlib, json,shutil
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
results={}
for name in plan['cases']:
    hashes={}
    for arm in plan['arms']:
        src=P('cases')/name/arm
        dst=ev/name/arm
        dst.mkdir()
        for f in ['audit.bin','temps.bin','matlab.log','trace.bin','times.bin','steps.bin']:
            if (src/f).is_file():shutil.copyfile(src/f,dst/f)
        hashes[arm]={}
        for p in sorted((src/'output').glob('*/*.bin')):
            hashes[arm][p.name]=sha(p)
            if p.stem in ['aPAR','vegetation','radiation','fluxes','resistances','fluorescence_scalars']:shutil.copyfile(p,dst/p.name)
    results[name]=hashes
(ev/'outputs.json').write_text(json.dumps(results,indent=1))
with (ev/'SHA256SUMS').open('w',encoding='utf8',newline='\n') as g:
    for p in sorted(ev.rglob('*')):
        if p.is_file() and p.name!='SHA256SUMS':
            g.write(sha(p)+'  '+p.relative_to(ev).as_posix()+'\n')
for h in results.values():
    assert all(len(x)==23 for x in h.values())
    if 'raw' in h:assert h['raw']==h['exp4']
