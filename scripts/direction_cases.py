"""Paired angle-source experiment on the archived merged SCOPE reference."""
from pathlib import Path
import hashlib, json, shutil, sys

base = Path('recipe/cases/directional_brdf')
official = Path('recipe/model')
inv = json.loads((base/'inventory.json').read_bytes())
assert len(inv) == 118
sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(json.dumps(inv,sort_keys=True).encode()) == '3b2261b6efc2ed673d274801afceff29e288d10036928f620bb7758bb92242e6'
cases = {
    'short': {'s30':'30','s45':'45','s65':'30','fwd':'30,45','rev':'45,30',
              'repeat':'30,30,30','return30':'30,45,30','cab':'30,30','round':'30.001,30.002',
              'close':'30.00000001,30.00000002','custom':'30,45',
              'explicit':'45','dup':'30,45'},
    'native': {'native':'30,45','native45':'45'},
    'history': {'ts1':'','ts0':''}
}
for tag, tts in cases[sys.argv[1]].items():
    for mode in ['old','step']:
        folder = Path('pairs') / (tag+'-'+mode)
        shutil.copytree(base,folder)
        def update(name,before,after):
            p = folder/name
            s = p.read_text(encoding='utf8')
            assert s.count(before)==1, (p,before)
            p.write_bytes(s.replace(before,after).encode())
        anglefile = 'input/directional/brdf_angles2.dat'
        if tts:
            n = len(tts.split(','))
            update('input/input_data_default.csv','\ntts,30\n','\ntts,'+tts+'\n')
            if tag in ('s65','cab'):
                update('input/input_data_default.csv','\nCab,40\n','\nCab,'+('65' if tag=='s65' else '40,65')+'\n')
            if tag.startswith('native'):
                shutil.copyfile(official/anglefile,folder/anglefile)
            if tag=='explicit':
                (folder/anglefile).write_bytes(b'0 0\n20 45\n45 180\n26 0\n28 0\n32 0\n34 0\n30 2\n30 358\n')
            if tag=='custom':
                (folder/anglefile).write_bytes(b'45 180\n20 45\n0 0\n12.34567 17\n12.34567 17\n26 0\n')
            if tag=='dup':
                (folder/anglefile).write_bytes(b'45 180\n20 45\n0 0\n20 45\n30 0\n10 90\n0 0\n')
        else:
            n = 30
            shutil.copyfile(official/'set_parameter_filenames.csv',folder/'set_parameter_filenames.csv')
            update('input/setoptions.csv','0,simulation','1,simulation')
            update('input/setoptions.csv','2,soil_heat_method',tag[-1]+',soil_heat_method')
        anchor = 'else\n    directional = NaN;'
        update('SCOPE.m',anchor,'    direction_seed = directional;\n'+anchor)
        anchor = '            savebrdfoutput(options,directional,angles,spectral,Output_dir)'
        update('SCOPE.m',anchor,anchor+'\n            record_direction(k,directional,angles,spectral,soil,Output_dir);')
        if mode=='step':
            update('SCOPE.m','calc_brdf(constants,options,directional,','calc_brdf(constants,options,direction_seed,')
        shutil.copyfile('scripts/record_direction.m',folder/'src/supporting/record_direction.m')
        def norm(p):
            b=p.read_bytes()
            return b if p.suffix in ('.mat','.png') else b.replace(b'\r\n',b'\n')
        files={p.relative_to(folder).as_posix():sha(norm(p)) for p in folder.rglob('*')
               if p.is_file() and p.name!='inventory.json'}
        (folder/'run.json').write_text(json.dumps(dict(steps=n,files=files),sort_keys=True,indent=2))
        if mode=='old':
            prior=files
        else:
            assert [p for p in files if files[p]!=prior[p]]==['SCOPE.m']
        print(folder,n,files['SCOPE.m'])
