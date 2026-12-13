function [b, fb, steps] = fixedp_brent_ari(func, x0, corner, tol)
% R validation only. Vector form of the upstream Brent method (A. Kornfeld).
% Use full-size function evaluations and masked updates for each leaf.
assert(isempty(corner) && tol == 1e-7);
% Resolve carbon diffusion at a finer scale than the original absolute tolerance.
tol=1e-13;
[fa,b] = func(x0);
a = x0 + zeros(size(b));
fa = fa + zeros(size(b));
fb = func(b);
checkfinite(a,b,fa,fb);
steps = zeros(size(b));
active = abs(fb)>tol;
if ~any(active(:)), return; end

% Extrapolate only when two distinct function values have the same sign.
idx = active & sign(fa)==sign(fb) & fa~=fb;
if any(idx(:))
    s = b;
    s(idx) = b(idx)-fb(idx).*(b(idx)-a(idx))./(fb(idx)-fa(idx));
    fs = func(s);
    checkfinite(s(idx),fs(idx));
    take = idx & sign(fs)~=sign(fa);
    keep = take & abs(fb)<abs(fa);
    a(keep)=b(keep); fa(keep)=fb(keep);
    b(take)=s(take); fb(take)=fs(take);
end
same = active & min(abs(fa),abs(fb))>tol & sign(fa)==sign(fb);
swap(same & fb<fa);
neg = same & fb<0;
if any(neg(:))
    b(neg)=0;
    tmp=func(b); fb(neg)=tmp(neg);
    checkfinite(fb(neg));
end
for k=1:11
    pos = active & fa>tol & fb>tol;
    if ~any(pos(:)), break; end
    a(pos)=a(pos)-(b(pos)-a(pos));
    tmp=func(a); fa(pos)=tmp(pos);
    checkfinite(a(pos),fa(pos));
    swap(pos & fb<fa);
end
swap(active & abs(fa)<abs(fb));
active = abs(fb)>tol;
assert(~any(active(:) & sign(fa(:))==sign(fb(:))), 'C12:bracket','No Ci bracket');

c=a; fc=fa;
step=3*(a-b); last=step;
bisect=abs(fb)==abs(fa);
for k=1:100
    if ~any(active(:)), break; end
    steps(active)=k;
    gap=a-b;
    prev=last; last=step;
    interp=active & ~bisect;
    quad=interp & fa~=fc & fb~=fc;
    sec=interp & ~quad;
    r=zeros(size(b)); p=r; q=r;
    r(interp)=fb(interp)./fa(interp);
    p(sec)=gap(sec).*r(sec); q(sec)=1-r(sec);
    if any(quad(:))
        u=fc(quad)./fa(quad); v=fb(quad)./fc(quad);
        p(quad)=v.*(gap(quad).*u.*(u-r(quad))-(b(quad)-c(quad)).*(r(quad)-1));
        q(quad)=(u-1).*(r(quad)-1).*(v-1);
    end
    checkfinite(p(interp),q(interp));
    use=interp & abs(p)<0.75*abs(gap.*q) & abs(p)<0.5*abs(prev.*q);
    step(use)=p(use)./q(use);
    mid=active & ~use;
    step(mid)=-gap(mid)/2; last(mid)=step(mid);
    s=b; s(active)=b(active)-step(active);
    fs=func(s);
    checkfinite(s(active),fs(active));
    bisect=abs(fs)>abs(fb);
    opposite=sign(fs)~=sign(fb);
    wins=active & ~bisect;
    loses=active & bisect;
    c(active)=b(active); fc(active)=fb(active);
    i=loses & ~opposite;
    b(i)=a(i); fb(i)=fa(i);
    i=wins & opposite;
    c(i)=a(i); fc(i)=fa(i);
    a(i)=b(i); fa(i)=fb(i);
    b(wins)=s(wins); fb(wins)=fs(wins);
    a(loses)=s(loses); fa(loses)=fs(loses);
    last(loses)=step(loses);
    active=abs(fb)>tol;
end
fb=func(b);
checkfinite(b,fb);
assert(all(abs(fb(:))<=tol),'C12:limit','Unsolved Ci after 100 iterations');

    function swap(mask)
        [a(mask),b(mask)]=deal(b(mask),a(mask));
        [fa(mask),fb(mask)]=deal(fb(mask),fa(mask));
    end
end

function checkfinite(varargin)
for j=1:nargin
    x=varargin{j};
    assert(isreal(x) && all(isfinite(x(:))),'C12:finite','Nonfinite Ci response');
end
end
