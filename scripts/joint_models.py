"""Counterfactual solvers on exp4, one complete canopy model per arm."""
from joint_prepare import *
def solver(path,arm):
    if arm=='raw':return
    adaptive=int(arm in ['adapt','both'])
    retain=int(arm in ['keep','both'])
    strict=int(arm in ['strict','shift'])
    switch={'mixed':24,'root':0,'strict':0,'shift':0}.get(arm,101)
    p=path/'SCOPE.m'
    t=rd(p)
    t=sub(t,'for k = 1:telmax','for k = 1:telmax\n    coreJ=tic;')
    t=sub(t,'        %% energy balance','        timerJ=tic;\n        %% energy balance')
    t=sub(t,'        %% fluorescence radiative transfer model','        timeJ=toc(timerJ);\n        %% fluorescence radiative transfer model')
    t=sub(t,'    %% write output',"""    measJ=[k timeJ toc(coreJ) iter.counter];
    fidJ=fopen('times.bin','a','ieee-le');fwrite(fidJ,measJ,'double');fclose(fidJ);
    %% write output""")
    wr(p,t)
    p=path/'src/fluxes/ebal.m'
    t=rd(p)
    marker='while CONT                          % while energy balance does not close'
    t=sub(t,marker,f"""adaptJ={adaptive};keepJ={retain};strictJ={strict};switchJ={switch};
if {int(arm=='shift')},meteo.L=zEff/.3;Tch=Tch-1;Tcu=Tcu+1;end
initJ=[Tch(:);Tcu(:);Ts(:)];aJ=.85;lastPhysJ=Inf;
recJ=zeros(101,34);outerJ=struct('inner',1e-4,'bracket',0,'nodes',0,'phase',0);
if strictJ,outerJ.inner=1e-8;end
"""+marker)
    t=sub(t,'    if ~CONT\n',"""    assert(joint && options.MoninObukhov && SoilHeatMethod==2 && numel(Tcu)==nl)
    zJ=zEff/aeroLin; tarJ=zEff/meteo.L;
    maxJ=max([maxEBerch,maxEBercu,maxEBers,abs(budget)]);
    phiJ=max(maxJ,1000*abs(tarJ-zJ));
    recJ(counter,1:23)=[k counter nl zJ tarJ tarJ-zJ meteo.ustar rac ras Htot Hv Ewater ...
        maxEBerch maxEBercu maxEBers budget min(Tch(:)) max(Tch(:)) min(Tcu(:)) max(Tcu(:)) Ts(:)' max(bcu.gs(:))];
    recJ(counter,30:34)=[aJ phiJ outerJ.bracket outerJ.nodes outerJ.phase];
    if strictJ
        CONT=(maxJ>1e-7 || abs(tarJ-zJ)>1e-8) && counter<maxit+1;
    end
    if outerJ.phase>0 && counter<maxit+1,CONT=true;end
    if ~CONT
""")
    t=sub(t,'    Wc=1;',"""    if counter>switchJ
        if switchJ>0 && counter==switchJ+1
            Tch=initJ(1:nl);Tcu=initJ(nl+1:2*nl);Ts=initJ(end-1:end);
            meteo.L=-Inf;recJ(counter,28)=20;continue
        end
        T0J=[Tch(:);Tcu(:);Ts(:)];
        RJ=[EBerch(:);EBercu(:);EBers(:)];
        turbJ=[lEch+Hch;lEcu+Hcu;lEs+Hs];
        waterJ=(Mair/MH2O-1)*cp*(Ta+273.15)/(1+(Mair/MH2O-1)*e_to_q*ea);
        VJ=[Hch+waterJ*lEch./lambdah;Hcu+waterJ*lEcu./lambdau;Hs+waterJ*lEs./lambdas].*...
           [LAI/nl*(1-Fc(:));LAI/nl*Fc(:);Fs(:)];
        gammaJ=constants.kappa*constants.g*zEff/(rhoa*cp*(meteo.Ta+273.15)*meteo.ustar^3);
        if ~isfield(outerJ,'K')
            outerJ.K=joint_kernel(rad,soil,leafbio,canopy,Fc,Fs);
            checkJ=outerJ.K*(sigmaSB*(T0J+273.15).^4)-[rad.Rnhct;rad.Rnuct;.65*rad.Rnhst;.65*rad.Rnust];
            assert(max(abs(checkJ))<1e-7 && abs(sum(VJ)-Hv)<1e-7);
        end
        [outerJ,T1J,qJ,evJ]=joint_outer(outerJ,T0J,zJ,RJ,turbJ,VJ,Hv,gammaJ,maxJ,sigmaSB);
        if counter==maxit && outerJ.phase>0
            T1J=outerJ.T;qJ=outerJ.q;outerJ.phase=0;evJ=29;
        end
        recJ(counter,28:29)=[evJ sinh(qJ)];
        Tch=T1J(1:nl);Tcu=T1J(nl+1:2*nl);Ts=T1J(end-1:end);
        meteo.L=zEff/sinh(qJ);
        continue
    end
    Wc=1;""")
    t=sub(t,'    base=stateIn+0.85*delta;',"""    recJ(counter,24:27)=[norm(delta) lastMerit size(histG,2) resumed];
    if adaptJ
        if phiJ>1.2*lastPhysJ || norm(delta)>1.2*lastMerit
            aJ=max(.12,aJ*.55);
        elseif phiJ<.7*lastPhysJ && norm(delta)<lastMerit
            aJ=min(.85,1.18*aJ);
        end
        lastPhysJ=phiJ;
        % Rescale all stored images to the current relaxation parameter.
        if ~isempty(histG),histX=rawXJ+aJ*histG;end
    end
    recJ(counter,30)=aJ;
    base=stateIn+aJ*delta;""")
    t=sub(t,'        trial=fallback;histG=[];histX=[];lastMerit=Inf;',"""        recJ(counter,28)=1;trial=fallback;lastMerit=Inf;
        if keepJ && ~isempty(histG)
            ixJ=max(1,size(histG,2)-3):size(histG,2);
            histG=histG(:,ixJ);histX=histX(:,ixJ);
            if adaptJ,rawXJ=rawXJ(:,ixJ);end
        else
            histG=[];histX=[];
        end""")
    t=sub(t,'        lastMerit=norm(delta);fallback=stateIn+0.5*delta;',"""        lastMerit=norm(delta);fallback=stateIn+min(.5,.5*aJ/.85)*delta;""")
    t=sub(t,'    histG=[histG delta]; histX=[histX base];',"""    if adaptJ
        if isempty(histG),rawXJ=[];end
        rawXJ=[rawXJ stateIn];if size(rawXJ,2)>10,rawXJ(:,1)=[];end
    end
    histG=[histG delta]; histX=[histX base];""")
    t=sub(t,'        if size(histG,2)==2','        recJ(counter,28)=2;\n        if size(histG,2)==2')
    t=sub(t,'        resumed=true;trial=initialState;', '        recJ(counter,28)=3;resumed=true;trial=initialState;')
    t=sub(t,'        trial=best;histG=delta;', '        recJ(counter,28)=4;trial=best;histG=delta;')
    t=sub(t,'    Tch=reshape(trial',"""    if adaptJ && size(histG,2)==1,rawXJ=stateIn;end
    recJ(counter,29)=sinh(trial(end)/wz);
    Tch=reshape(trial""")
    t=sub(t,'%% 2.2 emmissivity calculation',"""jf=fopen('trace.bin','a','ieee-le');fwrite(jf,recJ(1:counter,:)','double');fclose(jf);
%% 2.2 emmissivity calculation""")
    wr(p,t)
    for name in ['joint_outer.m','joint_kernel.m']:shutil.copyfile(P('scripts')/name,p.parent/name)
def build(group,cfg,arms,tag):
    folder=generate(group)
    src=folder/'exp4'
    inputs(src,cfg)
    for a in arms:
        if a!='exp4':shutil.copytree(src,folder/a)
    for a in arms:
        solver(folder/a,a)
        inv(folder/a)
    plan(folder,cfg,arms,tag)
def main(job):
    group,part=job.split('-')
    stress=json.loads(rd('scripts/joint_cases.json'))[group]
    methods=['exp4','adapt','keep','both','root','mixed']
    if part=='pilot':
        cfg=stress+[[i,2,1] for i in [1,3,42,55,97,159]]
        arms=['raw']+methods+['strict','shift']
    else:
        j=int(part)
        cfg=[[i,u,1] for u in [.2,.5,1,2,5] for i in range(j+1,161,4)]
        seq=(j+4*(group=='bsm'))%6
        arms=methods[seq:]+methods[:seq]+['strict']
        if j==0:arms+=['raw']
    build(group,cfg,arms,job)
if __name__=='__main__':main(sys.argv[1])
