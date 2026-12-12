function capture09(k,mly,c,s,a,z,o,t,pre,r,g,m,C,u,h,f,R,it,opt)
assert(opt.lite && opt.MoninObukhov && opt.soil_heat_method==2)
assert(isequal(a.W,z.W))
q.k=k; q.L=c.LAI; q.n=c.nlayers; q.mly=mly; q.rin=m.Rin; q.ustar=m.ustar;
if mly.mult09==1 && strcmp(mly.rule09,'mix')
    q.a=a; q.z=z;
else
    q.a=rmfield(a,'bank'); q.z=rmfield(z,'bank');
end
% Consecutive identical rows are stored once. Verify lossless reconstruction.
n=q.n;
F=[o.refl(:,s.IwlP),o.tran(:,s.IwlP),o.kChlrel,o.kCarrel,...
    reshape(o.Mb,[],n)',reshape(o.Mf,[],n)',o.reflZ(:,s.IwlP),o.tranZ(:,s.IwlP)];
idx=[true;any(F(2:end,:)~=F(1:end-1,:),2)];
q.key=cumsum(idx); q.spectra=F(idx,:);
assert(isequaln(F,q.spectra(q.key,:)))
q.wl=s.wlP; q.wlf=s.wlF; q.pre=pre(s.IwlP); q.post=r.refl(s.IwlP); q.sif=r.LoF_;
q.apar=c.Pntot; q.chl=c.Pntot_Cab; q.car=c.Pntot_Car; q.gpp=c.GPP; q.it=it.counter;
q.tc=f.Tcave; q.ts=f.Tsave; q.tu=t.Tcu; q.th=t.Tch; q.ps=g.Ps(:);
q.le=f.lEtot; q.lec=f.lEctot; q.les=f.lEstot; q.rn=f.Rntot; q.H=f.Htot; q.G=f.Gtot;
q.eb=q.rn-q.le-q.H-q.G;
P=g.Ps(1:n); P=P(:);
q.cellAPAR=P.*r.Pnu(:)+(1-P).*r.Pnh(:);
q.cellGPP=P.*u.Ag(:)+(1-P).*h.Ag(:);
q.cellChl=P.*r.Pnu_Cab(:)+(1-P).*r.Pnh_Cab(:);
q.cellCar=P.*r.Pnu_Car(:)+(1-P).*r.Pnh_Car(:);
q.cellTc=P.*t.Tcu(:)+(1-P).*t.Tch(:);
% Reconstruct water mass flux after solution using final component resistances.
rac=(q.L+1)*(R.raa+R.rawc); ras=(q.L+1)*(R.raa+R.raws);
es=@(T)6.107*10.^(7.5.*T./(237.3+T));
ev=@(T,ra,rs) C.rhoa./(ra+rs).*((es(T)-m.ea)*(C.MH2O/C.Mair/m.p));
lv=@(T)(2.501-0.002361*T)*1E6;
eu=ev(t.Tcu(:),rac,u.rcw(:)); eh=ev(t.Tch(:),rac,h.rcw(:));
T=[t.Tsh;t.Tsu]; e=ev(T,ras,R.rss); S=[1-g.Ps(end),g.Ps(end)];
q.cellET=3600*(P.*eu+(1-P).*eh);
q.et=q.L*mean(q.cellET)+3600*S*e;
q.lecheck=q.L*mean(P.*eu.*lv(t.Tcu(:))+(1-P).*eh.*lv(t.Tch(:)))+S*(e.*lv(T));
save(sprintf('step%02d.mat',k),'-struct','q','-v7')
end
