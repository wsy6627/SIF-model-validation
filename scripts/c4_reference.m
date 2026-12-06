function c4_reference
root = pwd;
addpath(fullfile(root,'model','src','fluxes'),fullfile(root,'model','src','IO'), ...
        fullfile(root,'model','src','supporting'));
target = fullfile(root,'reference');
mkdir(target);
c = define_constants;
bio = struct('Type','C4','Vcmax25',60,'BallBerrySlope',8,'BallBerry0',.01, ...
    'RdPerVcmax25',.015,'stressfactor',.85,'Kn0',2.48,'Knalpha',2.83,'Knbeta',.114, ...
    'TDP',define_temp_response_biochem);
src = struct('T',29,'Cs',420,'eb',19,'p',1003,'Oa',209,'Q',750);
before = controls(bio,src,c);
[status,reason] = system('git apply --ignore-space-change --directory=model -- scripts/S10.patch');
assert(status == 0, '%s', reason);
clear biochemical
rehash
assert(isequaln(before,controls(bio,src,c)), 'A working reference path changed');
copyfile(fullfile(root,'scripts','S10.patch'),target);
f = fopen(fullfile(target,'c4_temp_off.bin'),'w','ieee-le');
temps = [18 25 32 40];
for i = 1:numel(temps)
    src.T = temps(i);
    src.Q = 375*i;
    b = biochemical(bio,src,struct('apply_T_corr',0),c,.91);
    assert(b.Vcmax == .91*bio.Vcmax25);
    assert(b.Rd == bio.RdPerVcmax25*b.Vcmax);
    assert(abs(b.Vs/(b.Ci*1e-6*(src.p*1e-3))-20000*b.Vcmax) < 1e-6);
    fwrite(f,metrics(b),'double');
end
fclose(f);
end

function values = controls(bio,src,c)
values = zeros(10,3);
values(:,1) = metrics(biochemical(bio,src,struct('apply_T_corr',1),c,.91));
bio.Type = 'C3';
values(:,2) = metrics(biochemical(bio,src,struct('apply_T_corr',1),c,.91));
values(:,3) = metrics(biochemical(bio,src,struct('apply_T_corr',0),c,.91));
end

function values = metrics(b)
values = [b.A;b.Ag;b.Ci;b.rcw;b.eta;b.Kn;b.Phi_N;b.Ja;b.ps;b.fs];
end
