"""Stage only the selected cases. Do not run MATLAB. Input inventories use LF except MAT and PNG."""
from pathlib import Path
import json,hashlib,shutil,sys,difflib
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(p):
    b=p.read_bytes()
    return b if p.suffix in ('.png','.mat') else b.replace(b'\r\n',b'\n')
def digest(d):return sha(json.dumps(d,sort_keys=True,separators=(',',':')).encode())
def inventory(d):
    return {p.relative_to(d).as_posix():sha(norm(p)) for p in sorted(d.rglob('*')) if p.is_file() and p!=d/'inventory.json'}
def save(f,data):f.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n',encoding='utf8')
target='src/fluxes/biochemical.m'
before=b'biochem_out.Phi_N   = Kn./(Kn +Kp+Kf+Kd);'
after=b'biochem_out.Phi_N   = Kn./(Kn +Kpa+Kf+Kd);'
def pair(d,dst,pin):
    old=inventory(d)
    assert old==json.loads((d/'inventory.json').read_bytes()) and digest(old)==pin['sha256'],d.name
    a,b=dst/'original',dst/'candidate'
    for path in (a,b):shutil.copytree(d,path)
    original=(a/target).read_bytes()
    assert original.count(before)==1 and original.count(after)==0
    changed=original.replace(before,after)
    (b/target).write_bytes(changed)
    new=inventory(b)
    save(b/'inventory.json',new)
    assert inventory(a)==old and new.keys()==old.keys() and [k for k in old if old[k]!=new[k]]==[target]
    assert new[target]==pin['biochemical'] and digest(new)==pin['candidate']
    rows={}
    for file in old:
        x,y=[(t/file).read_bytes() for t in (a,b)]
        assert x==y if file!=target else y==x.replace(before,after)
        rows[file]=[sha(x),sha(y)]
    save(dst/'paired-raw.json',rows)
    (dst/'change.diff').write_bytes(b''.join(difflib.diff_bytes(difflib.unified_diff,norm(a/target).splitlines(True),norm(b/target).splitlines(True),b'a/'+target.encode(),b'b/'+target.encode(),n=2)))
    print(d.name,len(old),digest(old),digest(new),new[target])
def verify(dst,pin):
    for arm in ('original','candidate'):
        p=dst/arm
        inv=json.loads((p/'inventory.json').read_bytes())
        assert digest(inv)==pin[arm]
        for k,h in inv.items():assert sha(norm(p/k))==h,(p,k)
        raw=json.loads((dst/'paired-raw.json').read_bytes())
        for k in inv:assert sha((p/k).read_bytes())==raw[k][int(arm=='candidate')]
        files=sorted(p.glob('output/*/binary64/*.bin'))
        assert len(files)==23
        assert (p/'matlab.log').read_text(errors='replace').count('SCOPE_EBAL_DETAIL ')==pin['steps']
        assert any(f.name=='vegetation.bin' and f.stat().st_size==88*pin['steps'] for f in files)
        save(p/'result-sha256.json',{f.relative_to(p).as_posix():sha(f.read_bytes()) for f in p.rglob('*') if f.is_file() and f.relative_to(p).as_posix() not in inv})
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without -O')
    action,group,src,dst=sys.argv[1:]
    pins=json.loads(Path(__file__).with_name('pins.json').read_bytes())
    selected={k:v for k,v in pins.items() if group in ('all',v['group'])}
    assert selected
    for case,pin in selected.items():
        if action=='prepare':pair(Path(src)/case,Path(dst)/case,pin)
        elif action=='verify':verify(Path(dst)/case,pin)
        else:raise ValueError(action)
