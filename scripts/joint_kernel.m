function K=joint_kernel(rad,soil,leafbio,canopy,Fc,Fs)
% Linear map from sigma*T^4 to component net longwave emission including
% all multiple scattering. Ground feedback for method 2 included here.
n=numel(Fc);rho=rad.rho_dd(:,end);tau=rad.tau_dd(:,end);
R=rad.R_dd(:,end);X=rad.Xdd(:,end);
p=rad.iso4(:,end);q=rad.heat4(:);d=canopy.LAI/n;
el=1-leafbio.rho_thermal-leafbio.tau_thermal;es=1-soil.rs_thermal;
W=[el*diag(1-Fc(:)) el*diag(Fc(:)) zeros(n,2);zeros(1,2*n) es*Fs];
Y=zeros(n,n+1);V=zeros(n+1,n+1);V(end,end)=1;
for j=n:-1:1
    Y(j,:)=rho(j)*V(j+1,:);
    Y(j,j)=Y(j,j)+d*p(j);
    Y(j,:)=Y(j,:)/(1-rho(j)*R(j+1));
    V(j,:)=tau(j)*(R(j+1)*Y(j,:)+V(j+1,:));
    V(j,j)=V(j,j)+d*p(j);
end
D=zeros(n+1,n+1);
for j=1:n,D(j+1,:)=X(j)*D(j,:)+Y(j,:);end
U=R(2:n+1).*D(2:end,:)+V(2:end,:);
A=el*(p.*(D(1:n,:)+U)+[diag(q) zeros(n,1)]);
B=.65*es*D(end,:);
K=[A;A;B;B]*W-diag([2*el*ones(2*n,1);.65*es*ones(2,1)]);
end
