function x6_view(k,j,a,s,b,r,c,leaf,soil,gap,u,h)
ii=find(s.wlS>=500 & s.wlS<=600);
assert(numel(ii)==101);
angles=[a.tts a.tto a.psi];
pre=[b.Esun_(ii) b.Esky_(ii) b.Lo_(ii) b.refl(ii) b.rso(ii) b.rdo(ii) b.Eout_(ii)];
post=[r.Lo_(ii) r.refl(ii) r.rso(ii) r.rdo(ii) r.Eout_(ii)];
kn=u.Kn; kh=h.Kn;
lai=c.LAI; lidf=c.lidf; li=c.litab; az=c.lazitab;
ps=gap.Ps; po=gap.Po; pso=gap.Pso; rs=soil.refl(ii);
sif=r.LoF_;
if isfield(leaf,'reflZ') && ~isempty(leaf.reflZ)
    dr=leaf.reflZ(:,ii)-leaf.refl(:,ii);
    dt=leaf.tranZ(:,ii)-leaf.tran(:,ii);
else
    dr=[]; dt=[];
end
fields={'Emins_','Eplus_','Emind_','Eplud_','rho_dd','tau_dd','vb','vf'};
for f=1:numel(fields)
    rt.(fields{f})=b.(fields{f})(:,ii);
end
save(sprintf('view-%03d-%03d.mat',k,j),'angles','pre','post','kn','kh','lai','lidf','li','az','ps','po','pso','rs','dr','dt','rt','sif','-v7');
end
