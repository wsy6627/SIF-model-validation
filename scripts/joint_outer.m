function [s,next,q,event]=joint_outer(s,T,z,R,turb,V,Hv,gamma,merit,sb)
% Safeguarded reduced equation Rz=Hv+z/gamma, in q=asinh(z).
% Each call represents exactly one full physical evaluation in ebal.
q=asinh(z); event=0; next=T; v=Hv+z/gamma;
if ~isfield(s,'phase')
    s.phase=0;s.a=[];s.b=[];s.nodes=0;s.it=0;s.cut=0;
    s.bracket=0;s.oldq=[];s.move=0;
end
tol=max(5e-10,min(s.inner,2e-5/max(1,gamma)));
if s.phase==1
    % Combined leaf and soil temperature perturbation. Turbulent terms
    % depend locally on T at fixed stability; radiation is treated separately.
    s.dt=(turb-s.turb)./(T-s.T);
    s.hT=(V-s.V)./(T-s.T);
    s.phase=0;
elseif s.phase==2
    % Differentiate the already equilibrated inner equation with respect to q.
    Tp=-(s.J\((R-s.R)/(q-s.q)));
    slope=(v-s.v)/(q-s.q)+s.hT'*Tp;
    dq=-s.v/slope;
    if ~isfinite(dq) || ~isfinite(slope),dq=0;end
    if ~isempty(s.a) && ~isempty(s.b)
        a=min(s.a(1),s.b(1));b=max(s.a(1),s.b(1));
        tryq=s.q+dq;
        if ~(tryq>a && tryq<b)
            tryq=(s.a(1)*s.b(2)-s.b(1)*s.a(2))/(s.b(2)-s.a(2));
        end
        if s.cut>=2 || ~(tryq>a && tryq<b)
            tryq=(a+b)/2;s.cut=0;event=25;
        else
            event=24;
        end
        q=tryq;
    else
        way=-sign(s.v);
        if s.nodes==1
            step=min(2,max(.03,1.2*abs(dq)));
            if dq*way<=0,step=.5;end
        else
            step=min(3,max(1.6*abs(s.move),1.15*abs(dq)));
            if dq*way<=0,step=min(3,max(.5,1.7*abs(s.move)));end
        end
        q=s.q+way*step;event=23;
    end
    s.move=q-s.q;
    next=s.T+Tp*max(-.6,min(.6,s.move));
    if any(~isfinite(next)) || norm(next-s.T,inf)>10,next=s.T;end
    s.it=0;s.phase=0;s.oldq=s.q;
    return
else
    if s.it>0
        if merit>1.4*s.merit
            next=.5*(T+s.T);event=27;return
        end
        ok=abs(T-s.T)>2e-6;
        s.dt(ok)=(turb(ok)-s.turb(ok))./(T(ok)-s.T(ok));
        s.hT(ok)=(V(ok)-s.V(ok))./(T(ok)-s.T(ok));
    end
    s.T=T;s.turb=turb;s.V=V;s.R=R;s.q=q;s.v=v;s.merit=merit;
    if s.it==0 || mod(s.it,6)==0
        next=T+1e-4;s.phase=1;event=21;return
    end
end
s.J=s.K.*(4*sb*(s.T'+273.15).^3)-diag(s.dt);
if s.merit<=tol
    prev=Inf;
    if ~isempty(s.a) && ~isempty(s.b),prev=abs(s.a(1)-s.b(1));end
    if s.v<=0,s.a=[s.q s.v];else,s.b=[s.q s.v];end
    if ~isempty(s.a) && ~isempty(s.b)
        s.bracket=1;
        if abs(s.a(1)-s.b(1))>.85*prev,s.cut=s.cut+1;else,s.cut=0;end
    end
    s.nodes=s.nodes+1;
    next=s.T;q=s.q+1e-5;s.phase=2;event=22;
else
    step=-(s.J\s.R);
    if any(~isfinite(step)),error('Invalid thermal direction');end
    next=s.T+step*min(1,10/max(eps,norm(step,inf)));
    q=s.q;s.phase=0;s.it=s.it+1;event=26;
end
end
