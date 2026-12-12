function x6_state(k,c,v,m,t,flux,res,it,u,h,g,integr,r)
% Reconstruct vapour mass flux per element at the returned solver state.
q=c.MH2O/c.Mair/m.p;
sat=@(T)6.107*10.^(7.5.*T./(237.3+T));
lambda=@(T)(2.501-0.002361*T)*1E6;
rac=(v.LAI+1)*(res.raa+res.rawc);
ras=(v.LAI+1)*(res.raa+res.raws);
W=@(T,R)c.rhoa./R.*(sat(T).*q-m.ea.*q);
Ts=[t.Tsh;t.Tsu];
wc=W(t.Tcu,rac+u.rcw);
wh=W(t.Tch,rac+h.rcw);
ws=W(Ts,ras+res.rss);
p=g.Ps(1:end-1); soil=[1-g.Ps(end),g.Ps(end)];
agg=@(a,b)v.LAI*(meanleaf(v,a,integr,p)+meanleaf(v,b,'layers',1-p));
et=3600*[agg(wc,wh) soil*ws];
le_check=agg(wc.*lambda(t.Tcu),wh.*lambda(t.Tch))+soil*(ws.*lambda(Ts));
apar=v.Pntot; gpp=v.GPP; f761=r.F761;
save(sprintf('state-%03d.mat',k),'apar','gpp','f761','t','flux','res','it','et','le_check','wc','wh','ws','-v7');
end
