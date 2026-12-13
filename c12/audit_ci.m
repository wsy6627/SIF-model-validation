function audit_ci(Ci,Cs,ppm,frac,slope,g0,rh,rd,computeA,steps,strict)
% Same MATLAB kinetic state, independent bisection, no use of predicted Ci in bounds.
lo=frac.*Cs+zeros(size(Ci));
hi=Cs+1.6.*rd.*ppm./g0+1e-12+zeros(size(Ci));
assert(all(defect(lo)>=0,'all') && all(defect(hi)<=0,'all'));
for j=1:55
    x=(lo+hi)/2;
    pos=defect(x)>0;
    lo(pos)=x(pos); hi(~pos)=x(~pos);
end
ref=(lo+hi)/2;
assert(max(abs(defect(ref)),[],'all')<1e-15);
[f,A,g]=defect(Ci);
if strict
    assert(all(abs(f(:))<=1e-13) && all(Ci>=frac.*Cs,'all'));
end
fid=fopen('roots.bin','a','ieee-le');
assert(fid>0);
fwrite(fid,numel(Ci),'double');
fwrite(fid,[Ci(:) A(:) g(:) f(:) ref(:) steps(:) reshape(Cs+zeros(size(Ci)),[],1)],'double');
fclose(fid);
fprintf('C12_ROOT %d %d %.17g %.17g\n',numel(Ci),nnz(abs(f)>1e-7),max(abs(f(:))),max(abs(Ci-ref)./ppm,[],'all'));
    function [y,a,gs]=defect(x)
        a=computeA(x);
        amount=a.*ppm;
        gs=g0+max(0,slope.*amount.*rh./(Cs+1e-9));
        y=max(frac.*Cs,Cs-1.6.*amount./gs)-x;
    end
end
