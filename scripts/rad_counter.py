"""Further controls: test one changed step, tight solves and a wider damping sweep."""
from pathlib import Path as P
import sys,subprocess,shutil,json,hashlib
tag=sys.argv[1]
def wr(p,t):p.write_bytes(t.encode())
def rd(p):return P(p).read_text('utf8')
def run(p,*args):subprocess.run([sys.executable,'-B',p,*args],check=True)
def sub(t,a,b):
    assert t.count(a)==1,(a,t.count(a))
    return t.replace(a,b)
if tag=='focus':
    t=rd('scripts/diag_prepare.py')
    t=t[:t.index('for q in (1,2,4):')]+"""for q in [1,2,4]:
    add(grid=q)
    for x in [.3,.5,.7,.85]:add(grid=q,mode='strict',value=x)
for ix in range(42,63):
    for label in ['clear','skip','half']:
        add(mode=label,value=ix)
for x in [.090,.091,.0915,.09155,.0916,.09165,.0917,.09172,.09173,.091735,.09174,.09175,.0918,.092,.095]:
    add(mode='fixed',value=x)
"""+t[t.index("modes=['native'"):]
    t=sub(t,"'fixed','warm']","'fixed','warm','strict','skip','half']")
    t=sub(t,"'exp4','symHeat','expHeat']","'exp4']")
    t=sub(t,"elseif modeD==2","elseif modeD==2 || modeD==8")
    t=sub(t,"if modeD==6\n        CONT=", """if modeD==8
        CONT=(max(maxD,abs(budget))>1e-7 || abs(targetD-zD)>1e-10) && counter<maxit+1;
    elseif modeD==6
        CONT=""")
    t=sub(t,"    traceD(counter,32)=sinh", """    if (modeD==9 || modeD==10) && counter==paramD
        trial=base;
        if modeD==10,trial=stateIn+.5*delta;end
        traceD(counter,30)=modeD;
    end
    traceD(counter,32)=sinh""".replace('\n','\\n'))
    wr(P('focus.py'),t)
    run('focus.py')
else:
    group,part=tag.split('-')
    winds={'a':[.2,2.],'b':[.5,1.,5.]}[part]
    t=sub(rd('scripts/exp_prepare.py'),'winds=[.2,.5,1.,5.]','winds='+str(winds))
    wr(P('group.py'),t)
    run('group.py',group,'coupled','wind')
    ev=P('evidence')
    plan=json.loads(rd(ev/'plan.json'))
    case,=plan['cases']
    plan['arms']+=['sym50','exp450']
    for name in ['sym','exp4']:
        dst=P('cases')/case/(name+'50')
        shutil.copytree(dst.parent/name,dst)
        p=dst/'src/fluxes/ebal.m'
        wr(p,sub(rd(p),'base=stateIn+0.85*delta;','base=stateIn+0.50*delta;'))
        inv={f.relative_to(dst).as_posix():hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in sorted(dst.rglob('*')) if f.is_file()}
        wr(ev/case/(dst.name+'.sha.json'),json.dumps(inv,sort_keys=True))
    wr(ev/'plan.json',json.dumps(plan,indent=1))
