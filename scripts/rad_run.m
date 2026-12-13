function rad_run
root = pwd;
plan = jsondecode(fileread(fullfile(root,'evidence','plan.json')));
runs = dir(fullfile(root,'cases'));
runs = runs([runs.isdir] & ~ismember({runs.name},{'.','..'}));
failures = 0;
for j=1:numel(runs)
    for m=1:numel(plan.arms)
        arm=plan.arms{m};
        here=fullfile(runs(j).folder,runs(j).name,arm);
        cd(here);
        diary('matlab.log');
        fprintf('SCOPE %s %s %s %s\n',plan.solver,runs(j).name,arm,version);
        try
            execute_scope;
            for pair={'RTMs/RTMo','RTMs/RTMf','RTMs/RTMt_sb','fluxes/ebal'}
                [folder,code]=fileparts(pair{1});
                assert(strcmpi(which(code),fullfile(here,'src',folder,[code '.m'])));
            end
            if ~strcmp(arm,'clean'), assert(isfile('audit.bin')); end
        catch err
            disp(getReport(err,'extended','hyperlinks','off'));
            failures=failures+1;
            fclose('all');
        end
        diary off
        cd(root);
    end
end
assert(failures==0);
end

function execute_scope
SCOPE;
assert(isfile(fullfile(Output_dir,'fluxes.bin')));
fprintf('COMPLETE %d\n',telmax);
if contains(pwd,'single_sample') && isfile('audit.bin')
    tests(spectral,soil,canopy,angles,constants,meteo,options);
end
end

function tests(sp,soil,c,a,con,m,o)
o.lite=1; o.calc_vert_profiles=0;
c.Cv=1; w=sp.wlS; nw=numel(w);
f=fopen('edges.bin','w','ieee-le');
% n,LAI,leaf r,t,soil r,incident direct,diffuse,solar zenith
cases=[[30;60;120;240]*[1 zeros(1,7)]+repmat([0 3 0 0 0 0 100 35],4,1);...
 30 3 0 0 0 100 0 78;30 3 .2 .3 0 400 100 70;30 3 .2 .3 1 400 100 70;...
 30 3 .4 .6 1 400 100 78;30 3 0 1 0 400 100 70;30 3 1 0 1 400 100 78;...
 2 1e-6 .2 .3 1 5 3 25; 2 .05 .15 .12 0 .001 .002 80;60 6 .3 .2 .4 650 80 87];
for i=1:size(cases,1)
    p=cases(i,:);
    n=p(1); c.nlayers=n; c.LAI=p(2); c.xl=-(0:n)'/n;
    leaf.refl=p(3)*ones(n,nw); leaf.tran=p(4)*ones(n,nw);
    leaf.kChlrel=zeros(n,numel(sp.IwlP)); leaf.kCarrel=leaf.kChlrel;
    soil.refl=p(5)*ones(nw,1); a.tts=p(8);
    at.Esun_=p(6)*double(w>=501 & w<=1500); at.Esky_=p(7)*double(w>=501 & w<=1500);
    [r,g]=RTMo(sp,at,soil,leaf,c,a,con,m,o);
    ac=c.LAI*mean(r.Rnhc.*(1-g.Ps(1:n))+r.Rnuc.*g.Ps(1:n));
    as=r.Rnhs*(1-g.Ps(end))+r.Rnus*g.Ps(end);
    d=p(6)+p(7)-r.Eouto-r.Eoutt-ac-as;
    fwrite(f,[p';ac;as;d;r.checks],'double');
end
fclose(f);
end
