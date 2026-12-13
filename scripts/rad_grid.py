"""Repeat a fixed public subsample with 1x, 2x and 4x vertical resolution."""
import csv,json,shutil,hashlib
from pathlib import Path as P
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
name,=plan['cases']
folder=P('cases')/name
selected=sorted(set(range(5,161,10))|{2,9,124})
assert len(selected)==19
arms=['clean','base','full','sym','sif']
for arm in arms:
    p=folder/arm/'input/input_data_latin_hypercube.csv'
    with p.open(newline='') as f:rows=list(csv.reader(f))
    with p.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        for r in rows:
            assert len(r)==161
            if not any(r[2:]):w.writerow(r[:2]+['']*(len(selected)-1))
            else:w.writerow([r[0]]+[r[j] for j in selected])
for q in (2,4):
    for arm in ['base','full','sym','sif']:
        v=arm+str(q)
        shutil.copytree(folder/arm,folder/v)
        p=folder/v/'SCOPE.m'
        s=p.read_text(encoding='utf8')
        a='    nl              = canopy.nlayers;'
        assert s.count(a)==1
        p.write_bytes(s.replace(a,f'    canopy.nlayers = {q}*canopy.nlayers;\n'+a).encode())
        arms.append(v)
for arm in arms:
    p=folder/arm
    def digest(f):
        b=f.read_bytes()
        return hashlib.sha256(b if f.suffix in ('.png','.mat') else b.replace(b'\r\n',b'\n')).hexdigest()
    inv={f.relative_to(p).as_posix():digest(f) for f in sorted(p.rglob('*')) if f.is_file()}
    (ev/name/(arm+'.sha.json')).write_text(json.dumps(inv,sort_keys=True))
plan.update(selected=selected,arms=arms)
(ev/'plan.json').write_text(json.dumps(plan,indent=1))
