"""Construct independent MATLAB experiments from pinned public source and recipes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

CODE = Path(__file__).resolve().parent
ROOT = CODE.parent
RECIPE = 'fc058e428cb7351ba840e39d190745925b277a57'
NPQ = '53d784fe22e49418c8784aade2cbe652e42d04ff'
GRID = '999ae21ad897e4e7964cf10fbccf79b9e86d5996'
UPSTREAM = '5ce7b76b2144fdf55fdf8e4cbe35218733c45bb9'
EVIDENCE = Path('results')
MODEL = Path('model')
READER = Path('recipes/scripts')
LAYERS = 'src/RTMs/fluspect_mSCOPE.m'
BRENT = 'src/supporting/fixedp_brent_ari.m'
BIO = 'src/fluxes/biochemical.m'


def export(ref, subdir, dest):
    names = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', ref, subdir], cwd=ROOT)
    for name in names.decode().splitlines():
        f = dest / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(subprocess.check_output(['git', 'show', f'{ref}:{name}'], cwd=ROOT))


def write(file, text):
    file.write_bytes(text.encode('utf8'))


def save(file, obj):
    write(file, json.dumps(obj, indent=2, sort_keys=True)+'\n')


def inventory(folder):
    result = {}
    for path in sorted(folder.rglob('*')):
        if path.is_file() and path.name != 'inventory.json':
            b = path.read_bytes()
            if path.suffix not in ('.mat', '.png'):
                b = b.replace(b'\r\n', b'\n')
            result[path.relative_to(folder).as_posix()] = hashlib.sha256(b).hexdigest()
    return result


def run(*args):
    subprocess.run([sys.executable, '-B', *args], check=True)


def patch(file):
    subprocess.run(['git','apply','--ignore-space-change','--unidiff-zero','--directory=model',file],check=True)


def edit(file, old, new):
    s = file.read_text(encoding='utf8')
    if s.count(old) != 1:
        raise ValueError(f'{file} expected one {old!r}')
    write(file, s.replace(old, new))


def add_s11(cases, template):
    sys.path.insert(0, str(READER.resolve()))
    from prepare_stress_case import prepare
    dest = Path('cases/S11')
    prepare(MODEL, dest, 'leaf-element')
    for f in ['SCOPE.m', 'soltir_tp7.m']:
        shutil.copyfile(template / f, dest / f)
    shutil.copytree(template / 'src', dest / 'src')
    cases['S11'] = dest


def legacy(block, pilot):
    export(NPQ, 'scripts', Path('npq'))
    export('2b154aa35614618a9db5604c56555bb12c70a933', 'scripts', Path('boundary'))
    for filename in ['hemi/scripts/hemi-pi.patch','boundary/scripts/bulk.patch','boundary/scripts/spectral.patch',
                     'npq/scripts/x6-D.patch','npq/scripts/npq.patch']:
        patch(filename)
    shutil.copytree(READER, 'scripts')
    if pilot:
        cfg = json.loads(Path('scripts/recipes.json').read_bytes())
        cfg['matrix']['options'] = {'detailed_leaf_angles':'lite-detailed'}
        save(Path('scripts/recipes.json'), cfg)
        run('scripts/prepare.py','layered')
        run('scripts/prepare.py','options')
    else:
        run('scripts/prepare.py',block)
    cases = {p.name:p for p in Path('cases').iterdir()}
    for d in cases.values():
        assert inventory(d) == json.loads((d/'inventory.json').read_bytes())
    if pilot or block == 'spectrum':
        add_s11(cases, cases['detailed_leaf_angles' if pilot else 'lhs-spectrum'])
    if block == 'standard':
        export('96278191ca821b767eda7939c6a9696d2f662025','scripts',Path('fixtures'))
        patch('scripts/lite.patch')
        shutil.copyfile('fixtures/scripts/S10.patch','scripts/S10.patch')
        shutil.copyfile(CODE/'fixedp_brent_ari.m',MODEL/BRENT)
    return cases


def coupled(block, pilot):
    if ROOT != Path.cwd():
        shutil.copytree(ROOT/'scripts','scripts')
    if pilot:
        cfg = json.loads((READER/'recipes.json').read_bytes())
        cfg['matrix']['standard'] = {'detailed_leaf_angles':'lite-detailed'}
        # Put detailed in series without adding the default temperature probe.
        save(READER/'recipes.json', cfg)
    run('scripts/aero_prepare.py','R','series' if pilot else block,'verify')
    run('scripts/factor.py')
    plan = json.loads(Path('evidence/plan.json').read_bytes())
    assert plan['arms'] == ['project']
    cases = {n:Path('cases')/n/'project' for n in plan['cases'] if not (pilot and n.startswith('history'))}
    for n,d in cases.items():
        assert inventory(d) == json.loads(Path('evidence',n,'project.json').read_bytes())
        assert 'fixedp_brent_ari(@' not in (d/BIO).read_text(encoding='utf8')
    if pilot:
        add_s11(cases, cases['detailed_leaf_angles'])
    return cases


def remap(file):
    text = file.read_text(encoding='utf8')
    assert text.count('in1= max(1,indStar(i));') == 1
    bank = text[:text.index('            in1=')].splitlines()
    bank = '\n'.join(line for line in bank if 'indStar =' not in line)
    write(file, bank+'\n        end\n'+(CODE/'overlap.mpart').read_text(encoding='utf8'))


def trace(d, strict):
    bio = d/BIO
    call = next(x for x in bio.read_text(encoding='utf8').splitlines() if x.startswith('    [Ci] = fixedp_brent_ari('))
    step = 'steps' if strict else 'NaN(size(Ci))'
    replacement = call.replace('[Ci]', '[Ci,~,steps]') if strict else call
    replacement += f'\n    audit_ci(Ci,Cs,ppm2bar,minCi,BallBerrySlope,BallBerry0,RH,Rd,computeA_fun,{step},{int(strict)});'
    edit(bio, call, replacement)
    shutil.copyfile(CODE/'audit_ci.m',d/'src/supporting/audit_ci.m')


def forward(folder):
    # Evaluate g directly on interior solutions. Only active constraints
    # and the algebraic zero-intercept branch use an inverse CO2 gradient.
    file = folder / BIO
    line = next(s for s in file.read_text(encoding='utf8').splitlines() if s.startswith('gs ') and 'Cs-Ci' in s)
    edit(file, line, '''if all(BallBerry0 == 0)
    gs = max(0, 1.6 * A .* ppm2bar ./ (Cs-Ci));
else
    gs = gsFun(Cs,RH,A.*ppm2bar,BallBerrySlope,BallBerry0);
    gap = Cs-Ci;
    active = Ci <= minCi.*Cs & gap>0;
    gs(active) = 1.6.*A(active).*ppm2bar./gap(active);
    assert(all(isfinite(gs(:))) && all(gs(:)>0));
end''')


MD12 = 'src/fluxes/biochemical_MD12.m'


def md12(folder):
    # Bundle sheath, alpha = 0. von Caemmerer 2021 equations 21-24.
    file = folder / MD12
    edit(file, '+Rd.*dum5;', '-Rd.*dum5;')
    line = next(x for x in file.read_text(encoding='utf8').splitlines() if x.startswith('J      = (Q2+Jms'))
    edit(file,line,line+'''
if strcmp(Type,'C4')
    t = Q2 + Jms;
    valid = t>0;
    jprod = Q2.*Jms;
    J(valid) = 2.*jprod(valid)./(t(valid)+sqrt(t(valid).^2-4*THETA.*jprod(valid)));
end''')
    line = next(x for x in file.read_text(encoding='utf8').splitlines() if x.startswith('        Aj    =  (-b - sqrt'))
    edit(file,line,line+'''
        neg = b<0;
        denominator = -b+sqrt(b.^2-4.*a.*c);
        Aj(neg) = 2.*c(neg)./denominator(neg);''')
    s = file.read_text(encoding='utf8')
    i = s.index('        if any(A==Ac)')
    j = s.index('\n        end', i) + len('\n        end')
    # Invert the light-limited quadratic in y = J/5 (x=0.4).
    write(file, s[:i]+'''        assert(alpha==0 && x==0.4);
        limited = (A==Ac);
        h = gbs.*gam.*O;
        u = gbs.*Cm - Rm;
        invB = u - Rd - h - 2.*A;
        invC = (A+Rd).*(A-u-7.*h./3);
        disc = invB.^2 - 4.*invC;
        ok = limited & A~=0 & disc>=0;
        Ja(limited) = NaN;
        Ja(ok) = 2.5.*(sqrt(disc(ok))-invB(ok));''' + s[j:])


def build(mode, block):
    pilot = block == 'pilot'
    assert mode in ('default','coupled')
    EVIDENCE.mkdir()
    export(RECIPE,'scripts',Path('recipes'))
    export('1592010b5e780ea87b6754669c7fc4823440eaf4','scripts',Path('hemi'))
    cases = (legacy if mode=='default' else coupled)(block,pilot)
    if block == 'standard':
        forward(MODEL)
        md12(MODEL)
    forcing = {'mdcool': (1000,12,10,410), 'mdbright': (1100,25,15,410),
               'mddry': (900,33,10,310), 'mdlow': (850,26,15,180)}
    cases = {name: cases['s2_magnani_c4'] for name in forcing}
    tests = []
    for name,source in sorted(cases.items()):
        arms = ['history','r0','c1','c2','both'] if pilot else ['prior', 'both']
        if mode=='default' and name in ['S11','detailed_leaf_angles']:
            arms += ['trace0','trace2'] if pilot else ['trace2']
        if name=='layered_batch' and pilot:
            arms += ['single600','single590']
        prior = inventory(source)
        for arm in arms:
            target = Path('run')/name/arm
            shutil.copytree(source,target,ignore=shutil.ignore_patterns('inventory.json'))
            if arm!='history':
                edit(target/'SCOPE.m','elseif k == 1 && options.mSCOPE','elseif options.mSCOPE')
            if arm not in ('history','r0','c2','trace0'):
                remap(target/LAYERS)
            if mode=='default' and arm not in ('history','r0','c1','trace0'):
                shutil.copyfile(CODE/'fixedp_brent_ari.m',target/BRENT)
            if mode=='default': forward(target)
            if arm == 'both': md12(target)
            for token,value in zip(('Rin,600','Ta,20','ea,15','Ca,410'),forcing[name]):
                edit(target/'input/input_data_default.csv',token+'\n',token.split(',')[0]+','+str(value)+'\n')
            if arm.startswith('trace'):
                trace(target, arm=='trace2')
            if arm.startswith('single'):
                edit(target/'input/input_data_default.csv','Rin,600,590','Rin,'+arm[-3:])
            files = inventory(target)
            changed = {k for k in files.keys()|prior.keys() if prior.get(k)!=files.get(k)}
            assert changed <= {'SCOPE.m', LAYERS, BRENT, BIO, MD12, 'src/supporting/audit_ci.m','input/input_data_default.csv'}
            entry = EVIDENCE/name/arm
            entry.mkdir(parents=True)
            save(entry/'inventory.json',files)
            tests.append(dict(name=name,arm=arm,delta=sorted(changed)))
    save(EVIDENCE/'plan.json',dict(mode=mode,block=block,tests=tests,upstream=UPSTREAM,
                                  commit=os.getenv('GITHUB_SHA','local')))
    key = mode+'-'+block
    signature = hashlib.sha256()
    for p in sorted(EVIDENCE.glob('*/*/inventory.json')):
        signature.update(p.relative_to(EVIDENCE).as_posix().encode())
        signature.update(p.read_bytes())
    digest = signature.hexdigest()
    print('INPUTS', key, len(tests), digest)
    if os.getenv('GITHUB_ACTIONS'):
        assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=MODEL).decode().strip()==UPSTREAM
        assert json.loads((CODE/'pins.json').read_bytes())[key] == digest
    return digest


if __name__ == '__main__':
    build(*sys.argv[1:])
