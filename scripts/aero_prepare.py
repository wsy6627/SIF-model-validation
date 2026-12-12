"""Public SCOPE fixtures for paired roughness resistance tests."""
from pathlib import Path as P
import json, hashlib, sys, subprocess, shutil, difflib, re
from collections import Counter
sys.path.insert(0, str(P('recipes/scripts').resolve()))
from prepare_stress_case import prepare

edition, group, mode=sys.argv[1:]
assert mode in ('unstable','stable')
assert edition in ('B','R')
model=P('model')
cfg=json.loads(P('recipes/scripts/recipes.json').read_bytes())
out=P('evidence')
out.mkdir()
def read(f):
    b=f.read_bytes()
    return b if f.suffix in ('.mat','.png') else b.replace(b'\r\n',b'\n')
def sha(b):
    return hashlib.sha256(b).hexdigest()
def inventory(folder):
    return {p.relative_to(folder).as_posix():sha(read(p)) for p in sorted(folder.rglob('*')) if p.is_file()}
def patch(dst,src):
    subprocess.run(['git','apply','--ignore-space-change','--unidiff-zero',
                    '--directory='+dst.as_posix(),src],check=True)
def unique(text,anchor,replace):
    assert text.count(anchor)==1,anchor
    return text.replace(anchor,replace)
def put(f,t):
    f.write_bytes(t.encode('utf8'))
def writejson(f,d):
    put(f,json.dumps(d,indent=2,sort_keys=True))
base={n:read(model/n) for n in cfg['official_files']}
for n,h in cfg['official_files'].items():
    assert sha(base[n])==h,n
if edition=='R':
    for p in ['hemi/scripts/hemi-pi.patch','scripts/bulk.patch','scripts/spectral.patch']:
        patch(model,p)
matrix=cfg['matrix']
if group=='series':
    tests={**matrix['standard'],**matrix['layered'],**{'history'+str(x):'timeseries' for x in [0,1,3]}}
    if edition=='B':
        tests.pop('s4_equal')
        tests.pop('s4_perturbed')
        tests.update(s4_layered_time_series='S4-layered-time-series',
                     s4_short_layered_time_series='S4-short-layered-time-series')
elif group.startswith('options'):
    tests=dict(list(matrix['options'].items())[int(group[-1])-1::3])
else:
    tests=matrix[group]
# Original and 1a with both branches serve as repeatability controls.
# In 'single' the opposite branch stays original. In 'paired' it stays at 1a.
arms=['before','both','single','paired']
old=None
writejson(out/'plan.json',dict(edition=edition,block=group,mode=mode,arms=arms,cases=tests))
for name,recipe in tests.items():
    tmp=P('cases')/name
    init=tmp/'bare'
    if name.startswith('lhs-'):
        prepare(model,init,name)
    else:
        shutil.copytree(model/'input',init/'input')
        shutil.copyfile(model/'set_parameter_filenames.csv',init/'set_parameter_filenames.csv')
        for key,rid in cfg['cases'][recipe].items():
            rule=cfg['rules'][rid]
            b=base.get(rule.get('copy_from',key),b'')
            if 'replace_lines' in rule:
                lines=b.decode().splitlines(keepends=True)
                for start,end,replace in reversed(rule['replace_lines']):
                    lines[start:end]=replace
                b=''.join(lines).encode()
            assert sha(b)==rule['sha256'],key
            (init/key).parent.mkdir(exist_ok=True,parents=True)
            (init/key).write_bytes(b)
    if name.startswith('history'):
        f=init/'input/setoptions.csv'
        put(f,unique(f.read_text(encoding='utf8'),'2,soil_heat_method',name[-1]+',soil_heat_method'))
    shutil.copytree(model/'src',init/'src')
    for f in ['SCOPE.m','soltir_tp7.m']:
        shutil.copyfile(model/f,init/f)
    patches=['S6']+(['S4','lite','net-soil'] if edition=='R' else [])
    if name.startswith('s2_'):patches.append('S2')
    if name.startswith('s3_'):patches.append('S3')
    if name.endswith('_patched'):patches.append('S8')
    if name in ('layered_batch','layered_single'):patches.append('S7')
    for p in patches:patch(init,'recipes/scripts/'+p+'.patch')
    ebal='src/fluxes/ebal.m'
    res='src/fluxes/resistances.m'
    text=(init/res).read_text(encoding='utf8')
    line=next(r for r in text.splitlines() if re.match(r'^rar\s*=',r))
    assert re.sub(r'\s','',line.split('%')[0])=='rar=1./(kappa*ustar).*((zr-h)/(zr-d))-phs_zr+phs_h;'
    if old is None:old=text
    assert old==text
    caseout=out/name
    caseout.mkdir()
    prior=inventory(init)
    writejson(caseout/'bare.json',prior)
    for arm in arms:
        cond=arm!='before'
        target=tmp/arm
        shutil.copytree(init,target)
        f=target/ebal
        code=f.read_text(encoding='utf8')
        anchor='    [resist_out]  = resistances(constants,soil,canopy,meteo);'
        code=unique(code,anchor,'    aeroLin = meteo.L;\n'+anchor)
        anchor='    CONT        = ( maxEBercu'
        put(f,unique(code,anchor,P('scripts/aero_trace.txt').read_text(encoding='utf8')+'\n'+anchor))
        if cond:
            units='    rar = 1./(kappa*ustar).*((zr-h)/(zr-d) - phs_zr + phs_h);'
            if arm=='both':
                lines=['if unst || st',units]
            else:
                # Endpoint integral over displacement-corrected heights, rationalized for unstable flow.
                if mode=='unstable':
                    lines=['if unst','    rar = 1./(kappa*ustar).*((zr-h)/(zr-d)).*(2./(sqrt(1-16*(zr-d)./L)+sqrt(1-16*(h-d)./L)));']
                    other='st'
                else:
                    lines=['if st','    rar = 1./(kappa*ustar).*((zr-h)/(zr-d)).*(1+2.5*((zr-d)+(h-d))./L);']
                    other='unst'
                if arm=='paired':lines+=['elseif '+other,units]
            new='\n'.join(lines+['else','    '+line,'end'])
            put(target/res,unique(text,line,new))
        now=inventory(target)
        assert set(prior)==set(now)
        assert {k for k in prior if prior[k]!=now[k]}==({ebal,res} if cond else {ebal})
        if arm=='before':ref=now
        assert {k for k in ref if now[k]!=ref[k]}==({res} if cond else set())
        writejson(caseout/(arm+'.json'),now)
        if name==next(iter(tests)):
            put(out/('resistances-'+arm+'.txt'),(target/res).read_text(encoding='utf8'))
            if cond:
                put(out/(arm+'.diff'),''.join(difflib.unified_diff(text.splitlines(True),(target/res).read_text(encoding='utf8').splitlines(True),'before',arm)))
    print(name,patches,len(prior))
