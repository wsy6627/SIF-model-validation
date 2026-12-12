from pathlib import Path as P
import shutil, hashlib, json
out=P('evidence')
plan=json.loads((out/'plan.json').read_bytes())
fail=[]
for name in plan['cases']:
    for arm in plan['arms']:
        p=P('cases')/name/arm
        target=out/name/arm
        target.mkdir(exist_ok=True,parents=True)
        for f in ['matlab.log','aero.bin','snapshot.mat','units.csv','profile.csv']:
            if (p/f).exists():shutil.copyfile(p/f,target/f)
        if arm=='before' and (p/'input/setoptions.csv').exists():
            for f in ['input/setoptions.csv','input/input_data_latin_hypercube.csv','set_parameter_filenames.csv']:
                shutil.copyfile(p/f,target/P(f).name)
        for f in (p/'output').glob('*/**/*'):
            if f.is_file():
                dst=target/'output'/f.relative_to(p/'output')
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(f,dst)
        if not list(target.glob('output/*/fluxes.bin')):fail.append([name,arm])
(out/'missing.json').write_text(json.dumps(fail))
files=[f for f in out.rglob('*') if f.is_file()]
with (out/'SHA256SUMS').open('w',encoding='utf8',newline='\n') as g:
    for f in sorted(files):
        g.write(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(out).as_posix()+'\n')
print(len(files),'files',sum(f.stat().st_size for f in files),'bytes',fail)
assert not fail
