function execute_c12
root=pwd;
plan=jsondecode(fileread(fullfile(root,'results','plan.json')));
assert(contains(version,'25.2.0.3360999 (R2025b) Update 7'),version);
original=path;
failures=0;
for j=1:numel(plan.tests)
    t=plan.tests(j);
    here=fullfile(root,'run',t.name,t.arm);
    cd(here);
    path(original);
    diary('matlab.log');
    fprintf('C12 %s %s %s %s\n',plan.mode,t.name,t.arm,version);
    try
        evaluate(strcmp(plan.mode,'default'));
        for f={'fluspect_mSCOPE','fixedp_brent_ari','biochemical','ebal','resistances'}
            resolved=which(f{1});
            fprintf('SOURCE %s\n',resolved);
            assert(startsWith(resolved,[here filesep],'IgnoreCase',true));
        end
        if strcmp(plan.mode,'coupled'), assert(isfile('aero.bin')); end
        if startsWith(t.arm,'trace'), assert(isfile('roots.bin')); end
        fprintf('C12_OK\n');
    catch err
        disp(getReport(err,'extended','hyperlinks','off'));
        failures=failures+1;
        fclose('all');
    end
    diary off;
    cd(root);
end
path(original);
if strcmp(plan.block,'pilot') && strcmp(plan.mode,'default')
    cd(fullfile(root,'run','layered_batch','both'));
    addpath('src/RTMs','src/fluxes','src/supporting','src/IO');
    diary(fullfile(root,'results','probes.log'));
    probes;
    diary off;
    cd(root);
end
assert(failures==0);
end

function evaluate(convert)
% SCOPE clears its caller workspace. Keep the caller's plan outside this function.
if convert
    default_run;
else
    coupled_run;
end
end

function default_run
SCOPE;
if endsWith(pwd,fullfile('layered_single','both'))
    split_checks(mly,spectral,leafbio,optipar,nl);
end
if options.calc_vert_profiles
    save('snapshot.mat','profiles','-v7');
end
binary=fullfile(Output_dir,'binary64');
mkdir(binary);
copyfile(fullfile(Output_dir,'*.bin'),binary);
bin_to_csv(fnames,V,vmax,n_col,telmax,options);
fprintf('COMPLETE %d\n',telmax);
end

function coupled_run
SCOPE;
assert(isfile(fullfile(Output_dir,'fluxes.bin')));
fprintf('COMPLETE %d\n',telmax);
end

function probes
% Exercise the negative outcomes with synthetic maps and the real vector solver.
for mode={'finite','bracket','limit'}
    try
        fixedp_brent_ari(@(x) response(x,mode{1}),1,[],1e-7);
        error('C12:unexpected','Invalid response was accepted');
    catch err
        assert(strcmp(err.identifier,['C12:' mode{1}]),err.message);
        fprintf('Rejected %s\n',mode{1});
    end
end
bio=struct('Type','C3','Vcmax25',60,'BallBerrySlope',8,'BallBerry0',.01,...
    'RdPerVcmax25',.015,'stressfactor',.85,'Kn0',2.48,'Knalpha',2.83,'Knbeta',.114,...
    'Tyear',15,'beta',.51,'qLs',.94,'kNPQs',.06,'TDP',define_temp_response_biochem);
opt=struct('apply_T_corr',1);
c=define_constants;
src=struct('T',22,'Cs',420,'eb',15,'p',1003,'Oa',209,'Q',500);
one=biochemical(bio,src,opt,c,.91);
for col=1:2
    m=src;
    for key={'Q','T','Cs','eb'}
        m.(key{1})=repmat(src.(key{1}),2,2);
    end
    m.Q=zeros(2); m.Q(:,col)=[500;1000];
    b=biochemical(bio,m,opt,c,.91*ones(2));
    assert(abs(b.Ci(1,col)-one.Ci)<1e-10);
    fprintf('lit column %d Ci %.17g single %.17g\n',col,b.Ci(1,col),one.Ci);
end
fprintf('C12_PROBES_OK\n');
end

function [f,out]=response(x,mode)
switch mode
    case 'finite', f=NaN(size(x));
    case 'bracket', f=ones(size(x));
    case 'limit', f=2*double(x<1e-80)-1;
end
out=x+f;
end

function split_checks(mly,spectral,bio,optipar,nl)
bio.V2Z=0;
mly.pLAI=[.01 .01 2.98];
a=fluspect_mSCOPE(mly,spectral,bio,optipar,nl);
assert(all(isfinite(a.refl),'all') && all(isfinite(a.Mb),'all'));
for field={'pCab','pCca','pCdm','pCw','pCs','pN'}
    f=field{1};
    mly.(f)(:)=mly.(f)(1);
end
a=fluspect_mSCOPE(mly,spectral,bio,optipar,nl);
mly.pLAI=[3 0 0];
b=fluspect_mSCOPE(mly,spectral,bio,optipar,nl);
assert(isequaln(a,b));
fprintf('C12_SPLIT_OK\n');
end
