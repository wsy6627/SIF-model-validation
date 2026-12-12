"""Materialize the pinned public test recipes before invoking the MATLAB source."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from prepare_stress_case import prepare

model = Path('model')
recipes = json.loads(Path('scripts/recipes.json').read_bytes())
group = sys.argv[1]


def normalized(p):
    b = p.read_bytes()
    return b if p.suffix in ('.png','.mat') else b.replace(b'\r\n', b'\n')


def sha(data):
    return hashlib.sha256(data).hexdigest()


base = {}
for name, expected in recipes['official_files'].items():
    base[name] = normalized(model/name)
    assert sha(base[name]) == expected, name
for name, case in recipes['matrix'][group].items():
    dst = Path('cases')/name
    if name.startswith('lhs-'):
        prepare(model, dst, name)
    else:
        shutil.copytree(model/'input',dst/'input')
        shutil.copyfile(model/'set_parameter_filenames.csv',dst/'set_parameter_filenames.csv')
        for key, rule_id in recipes['cases'][case].items():
            rule = recipes['rules'][rule_id]
            src = base.get(rule.get('copy_from',key), b'')
            if 'replace_lines' in rule:
                lines = src.decode().splitlines(keepends=True)
                for start,end,replace in reversed(rule['replace_lines']):
                    lines[start:end] = replace
                src = ''.join(lines).encode()
            assert sha(src) == rule['sha256'], key
            (dst/key).parent.mkdir(exist_ok=True,parents=True)
            (dst/key).write_bytes(src)
    shutil.copytree(model/'src',dst/'src')
    for key in ['SCOPE.m','soltir_tp7.m']:
        shutil.copyfile(model/key,dst/key)
    patches = ['S6','S4','lite','ebal-diagnostics','net-soil']
    if name.startswith('s2_'): patches.append('S2')
    if name.startswith('s3_'): patches.append('S3')
    if name.endswith('_patched'): patches.append('S8')
    if name in ('layered_single','layered_batch'): patches.append('S7')
    for patch in patches:
        subprocess.run(['git','apply','--ignore-space-change','--unidiff-zero','--directory='+dst.as_posix(),
                        'scripts/'+patch+'.patch'],check=True)
    if group in ('standard','layered'):
        f=dst/'SCOPE.m'
        s=f.read_text(encoding='utf8')
        anchor='    %% write output'
        assert s.count(anchor)==1
        f.write_bytes(s.replace(anchor,"    trace_temperatures(k,thermal);\n"+anchor).encode())
        shutil.copyfile('scripts/trace_temperatures.m',dst/'src/supporting/trace_temperatures.m')
    inventory = {p.relative_to(dst).as_posix():sha(normalized(p))
                 for p in sorted(dst.rglob('*')) if p.is_file()}
    (dst/'inventory.json').write_text(json.dumps(inventory,indent=2))
    print(name, patches)
if group=='standard':
    subprocess.run(['git','apply','--ignore-space-change','--unidiff-zero','--directory=model',
                    'scripts/net-soil.patch'],check=True)
