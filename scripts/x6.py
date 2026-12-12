"""Generate paired trees. The official recipes run once before branching."""
from pathlib import Path
import hashlib,json,subprocess,shutil,sys
here=Path(__file__).resolve().parent
cases=json.loads((here/'x6-hashes.json').read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
if '--local' not in sys.argv:
    recipe=Path('scripts/recipes.json')
    config=json.loads(recipe.read_bytes())
    for group,items in config['matrix'].items():
        config['matrix'][group]={k:v for k,v in items.items() if k in cases}
    recipe.write_text(json.dumps(config))
    for group in ['options','layered','standard']:
        subprocess.run([sys.executable,'scripts/prepare.py',group],check=True)
def change(p,key,insert,after=False):
    s=p.read_text(encoding='utf8')
    assert s.count(key)==1,(key,p)
    s=s.replace(key,key+'\n'+insert if after else insert+'\n'+key)
    p.write_bytes(s.encode())
def inv(p):
    def digest(f):
        b=f.read_bytes()
        return sha(b if f.suffix in ['.png','.mat'] else b.replace(b'\r\n',b'\n'))
    return {f.relative_to(p).as_posix():digest(f) for f in sorted(p.rglob('*')) if f.is_file() and f.name!='inventory.json'}
for name,h in cases.items():
    source=Path('cases')/name
    check=inv(source)
    assert check==json.loads((source/'inventory.json').read_bytes())
    assert sha(json.dumps(check,sort_keys=True).encode())==h,name
    for arm in 'ABCD':
        p=Path('paired')/(arm+'_'+name)
        shutil.copytree(source,p)
        if arm!='A':
            subprocess.run(['git','apply','--ignore-space-change','--unidiff-zero','--directory='+p.as_posix(),str(here/('x6-'+arm+'.patch'))],check=True)
        z=p/'src/RTMs/RTMz.m'
        assert inv(p)['src/RTMs/RTMz.m']==dict(A='f0a4f5879755b0c1ac205e6ca6aa5b202c85023f370617a4ac163bd5710da804',B='2402da382e4d1dc5fdaf1c3e6f578c0982be071053b6bbb49ae42951dd21501b',C='5079bd6283db4445d979d34e2b193cfe92027dcaf3232faf32288b6f97cf6696',D='fc54d8db72854bf8bb99e7ad97bf43d9ad5d1872f39e3d5a76d471802f7e8470')[arm]
        for f in here.glob('x6_*.m'):
            shutil.copyfile(f,p/'src/supporting'/f.name)
        main=p/'SCOPE.m'
        change(main,'        %% radiative transfer model for PRI effects','        x6pre = rad;')
        change(main,'        %% computation of data products',"        x6_view(k,0,angles,spectral,x6pre,rad,canopy,leafopt,soil,gap,bcu,bch);")
        change(main,'    %% write output',"    x6_state(k,constants,canopy,meteo,thermal,fluxes,resistance,iter,bcu,bch,gap,integr,rad);")
        q=p/'src/supporting/calc_brdf.m'
        change(q,'    if options.calc_xanthophyllabs','    x6pre = directional_rad;')
        change(q,'        directional.Lo_ = directional_rad.Lo_;','        x6_view(1,j,directional_angles,spectral,x6pre,directional_rad,canopy,leafopt,soil,directional_gap,bcu,bch);',True)
        manifest=inv(p)
        if arm=='A':first=manifest
        else:assert [key for key in manifest if manifest[key]!=first[key]]==['src/RTMs/RTMz.m']
        (p/'run-inventory.json').write_text(json.dumps(manifest,indent=2))
        print(p,manifest['src/RTMs/RTMz.m'])
