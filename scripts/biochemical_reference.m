function biochemical_reference
root = pwd;
addpath(fullfile(root,'model','src','fluxes'),fullfile(root,'model','src','IO'), ...
        fullfile(root,'model','src','supporting'));
target = fullfile(root,'reference');
mkdir(target);
c = define_constants;
bio = struct('Type','C4','Vcmax25',60,'BallBerrySlope',8,'BallBerry0',.01, ...
    'RdPerVcmax25',.015,'stressfactor',.85,'Kn0',2.48,'Knalpha',2.83,'Knbeta',.114, ...
    'Tyear',15,'beta',.51,'qLs',.94,'kNPQs',.06,'TDP',define_temp_response_biochem);
src = struct('T',29,'Cs',420,'eb',19,'p',1003,'Oa',209,'Q',750);
opt = struct('apply_T_corr',0);
try
    biochemical(bio,src,opt,c,.91);
    error('Fixture:C4unexpectedPass','Expected the raw C4 path to fail');
catch err
    assert(~strcmp(err.identifier,'Fixture:C4unexpectedPass'));
    f = fopen(fullfile(target,'c4_temp_off.txt'),'wt');
    fprintf(f,'%s\n',getReport(err,'extended','hyperlinks','off'));
    fclose(f);
end

f = fopen(fullfile(target,'biochemical.bin'),'w','ieee-le');
for mode = 0:4
    if mode < 3
        bio.Type = 'C3';
    else
        bio.Type = 'C4';
    end
    opt.apply_T_corr = mode ~= 0;
    if mode == 2
        bio.BallBerry0 = 0;
        bio.g_m = .003;
    else
        bio.BallBerry0 = .01;
        if isfield(bio,'g_m'); bio = rmfield(bio,'g_m'); end
    end
    for i = 1:4
        src.T = 16 + 6*i;
        src.eb = 14 + i;
        src.Q = (i-1)*500;
        if mode < 4
            b = biochemical(bio,src,opt,c,.91);
            fwrite(f,[b.A;b.Ag;b.Ci;b.rcw;b.eta;b.Kn;b.Phi_N;b.Ja;b.ps;b.fs],'double');
        else
            b = biochemical_MD12(bio,src,opt,c,.91);
            fwrite(f,[b.A;NaN;b.Ci;b.rcw;b.eta;b.Kn;b.Phi_N;b.Ja;b.ps;b.fs],'double');
        end
    end
end
bio.Type = 'C3';
for i = 1:4
    src.T = 16 + 6*i;
    src.eb = 14 + i;
    src.Q = (i-1)*500;
    b = biochemical_MD12(bio,src,opt,c,.91);
    fwrite(f,[b.A;NaN;b.Ci;b.rcw;b.eta;b.Kn;b.Phi_N;b.Ja;b.ps;b.fs],'double');
end
fclose(f);
end
