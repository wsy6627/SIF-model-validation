function md12_grid
root = pwd;
here = fullfile(root,'run','mdcool','both','src');
addpath(fullfile(here,'fluxes'),fullfile(here,'IO'),fullfile(here,'supporting'));
assert(startsWith(which('biochemical_MD12'),here,'IgnoreCase',true));
assert(contains(version,'25.2.0.3360999 (R2025b) Update 7'));
c = define_constants;
bio = struct('Type','C4','Vcmax25',60,'BallBerrySlope',8,'BallBerry0',.01, ...
    'RdPerVcmax25',.015,'stressfactor',1,'Tyear',15,'beta',.51,'qLs',1,'kNPQs',0);
opt = struct('apply_T_corr',1);
src = struct('T',25,'Cs',400,'eb',15,'p',1013.25,'Oa',210,'Q',750);
data = NaN(11,5600);
idx = 0;
for q = [0 1 10 100 500 1000 2000 1e4 1e5 1e6]
    for cs = [.4 4 20 40 100 200 400 800]
        for ratio = [0 .005 .015 .03 .1 .25 .5 .75 1 1.25]
            for tc = [-5 5 15 25 35 45 55]
                src.T = tc;
                src.Cs = cs;
                src.Q = q;
                bio.RdPerVcmax25 = ratio;
                b = biochemical_MD12(bio,src,opt,c,1);
                idx = idx+1;
                data(:,idx) = [q;cs;ratio;tc;b.A;b.Ci;b.rcw;b.Ja;b.ps;b.fs;b.eta];
            end
        end
    end
end
assert(idx==5600 && isreal(data) && all(isfinite(data(5:7,:)),'all'));
mkdir('reference');
fid = fopen(fullfile('reference','md12_grid.bin'),'w','ieee-le');
assert(fwrite(fid,data,'double')==numel(data));
fclose(fid);
fprintf('MD12 grid %d, missing Ja %d\n',idx,nnz(isnan(data(8,:))));
end
