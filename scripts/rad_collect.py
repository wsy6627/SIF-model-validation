from pathlib import Path as P
import hashlib, json, shutil
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
results={}
for name in plan['cases']:
    hashes={}
    for arm in plan['arms']:
        src=P('cases')/name/arm
        dst=ev/name/arm
        dst.mkdir()
        for f in ['audit.bin','temps.bin','matlab.log','edges.bin','optical.bin']:
            if (src/f).is_file():shutil.copyfile(src/f,dst/f)
        hashes[arm]={}
        for p in sorted((src/'output').glob('*/*.bin')):
            hashes[arm][p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
            keep=plan.get('phase')!='wind' or p.stem in ['aPAR','vegetation','radiation','fluxes','resistances','fluorescence_scalars']
            if arm!='clean' and keep:shutil.copyfile(p,dst/p.name)
        if arm=='clean':
            shutil.copytree(src/'input',ev/name/'inputs')
            shutil.copyfile(src/'set_parameter_filenames.csv',ev/name/'set_parameter_filenames.csv')
    results[name]=hashes
    print(name,'unaltered binary tables',len(hashes['clean']),hashes['clean']==hashes[plan['arms'][1]])
(ev/'outputs.json').write_text(json.dumps(results,indent=1))
with (ev/'SHA256SUMS').open('w',encoding='utf8',newline='\n') as g:
    for p in sorted(ev.rglob('*')):
        if p.is_file() and p.name!='SHA256SUMS':
            g.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(ev).as_posix()+'\n')
for h in results.values():
    assert h['clean'] and h['clean']==h[plan['arms'][1]]
    assert all(set(x)==set(h['clean']) for x in h.values())
