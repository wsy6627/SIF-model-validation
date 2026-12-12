"""Build independent profile and rule pairs from the public merged recipe."""
from pathlib import Path
import hashlib, json, shutil, sys, csv
def sha(s): return hashlib.sha256(s).hexdigest()
def norm(p): return p.read_bytes() if p.suffix in {'.mat','.png'} else p.read_bytes().replace(b'\r\n',b'\n')
base=Path('cases/s4_layered_time_series')
here=Path('grid09')
inv=json.loads((base/'inventory.json').read_bytes())
assert len(inv)==120 and sha(json.dumps(inv,sort_keys=True).encode())=='42baf5e096d408ebfdb34f0fe1cf616b8ddc6bdd827ada6ac66310904f9a359a'
assert all(sha(norm(base/f))==h for f,h in inv.items())
case=sys.argv[1]
assert case in ('s4','thin','strong','twins')
factor=6 if case=='s4' else 5
for tag,mult in [('native',1),('refine',factor),('double',2*factor)]:
    for mode in ['mix','center','legacy']+(['target'] if mult>1 else []):
        rule='mix' if mode=='target' else mode
        repeat=1 if mode=='target' else mult
        d=Path('pairs')/f'{case}_{tag}_{mode}'
        shutil.copytree(base,d)
        (d/'inventory.json').unlink()
        if case!='s4':
            csvpath=d/'input/dataset for_verification/input_data_latin_hypercube_ts.csv'
            rows=list(csv.reader(csvpath.read_text().splitlines()))
            assert len(rows)==31 and rows[0][8]=='LAI'
            for row in rows[1:]: row[8]='6'
            with csvpath.open('w',newline='') as stream: csv.writer(stream).writerows(rows)
        src=d/'src/RTMs/fluspect_mSCOPE.m'
        original=norm(src).decode()
        (src.parent/'raw_grid09.m').write_bytes(original.replace('fluspect_mSCOPE','raw_grid09',1).encode())
        a=original.index('        indStar')
        b=original.index('        for i=1:')
        c=original.index('            in1=')
        # Keep the upstream single-leaf calls and array assignments for every input layer.
        func=original[:a].replace('[leafopt]','[leafopt,audit]').replace('optipar, nl)','optipar, nl, rule09)')
        src.write_bytes((func+original[b:c]+'        end\n'+(here/'map.txt').read_text()).encode())
        for name in ['capture09.m','profile09.m']:
            shutil.copyfile(here/name,d/'src/supporting'/name)
        script=d/'SCOPE.m'
        text=norm(script).decode()
        first='\n        leafopt = fluspect_mSCOPE(mly,spectral,leafbio,optipar, nl);'
        second='            leafoptZ        = fluspect_mSCOPE(mly,spectral,leafbio,optipar, nl);'
        anchor='    trace_temperatures(k,thermal);'
        for key in (first,second,anchor,'        %% energy balance'):
            assert text.count(key)==1,key
        layers='    nl              = canopy.nlayers;'
        assert text.count(layers)==1
        text=text.replace(layers,f'    canopy.nlayers=canopy.nlayers*{mult};\n'+layers)
        text=text.replace(first,f"""
        rule09='{rule}';
        mly=profile09(mly,'{case}');\n        mly.repeat09={repeat}; mly.mult09={mult}; mly.rule09=rule09;
        [leafopt,audit09]=fluspect_mSCOPE(mly,spectral,leafbio,optipar, nl, rule09);""")
        text=text.replace(second,"            [leafoptZ,auditZ09]=fluspect_mSCOPE(mly,spectral,leafbio,optipar, nl, rule09);")
        text=text.replace('        %% energy balance','        pre09=rad.refl;\n        %% energy balance')
        text=text.replace(anchor,"""    capture09(k,mly,canopy,spectral,audit09,auditZ09,leafopt,thermal,pre09,rad,gap,...
        meteo,constants,bcu,bch,fluxes,resistance,iter,options);
"""+anchor)
        script.write_bytes(text.encode())
        ii={p.relative_to(d).as_posix():sha(norm(p)) for p in d.rglob('*') if p.is_file()}
        changed={f for f,h in ii.items() if inv.get(f)!=h}
        assert changed=={'SCOPE.m','src/RTMs/fluspect_mSCOPE.m','src/RTMs/raw_grid09.m','src/supporting/capture09.m','src/supporting/profile09.m'}|({'input/dataset for_verification/input_data_latin_hypercube_ts.csv'} if case!='s4' else set())
        (d/'manifest.json').write_text(json.dumps(ii,sort_keys=True,indent=2))
        print(d,sorted(changed))
