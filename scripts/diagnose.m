function diagnose
root=pwd;
cd(strtrim(fileread('analysis/entry.txt')));
diary('matlab.log');fprintf('Drivers %s\n',version);
variants={'same','lwUp','lwDown','swUp','swDown','early','late'};
if isfile('speed5.csv'), variants=[variants,{'speed5','dense'}];end
if isfile('isbatch'),variants={'same'};end
errors=0;
for j=1:numel(variants)
    try
        a=variants{j};
        setenv('SCOPE_TEST',a);
        if ~isfile('isbatch'),copyfile([a '.csv'],fullfile('input','dataset FI','site.csv'),'f');end
        if isfile([a '.txt']),copyfile([a '.txt'],'elapsed.txt','f');end
        execute;
        for c={'half','fresh','short','reduce','rank','back'}
            replay([c{1} '_' a],a);
        end
        if strcmp(a,'same')
            for b={'half','fresh','short','reduce','rank','back'}
            for v=1:8
                replay([b{1} '_p' num2str(v)],['p' num2str(v)]);
            end
            end
        end
    catch exc
        disp(getReport(exc,'extended','hyperlinks','off')); errors=errors+1;
        fclose('all');
    end
end
diary off;
cd(root);
assert(errors==0)
end
function execute
SCOPE;
assert(strcmpi(which('ebal'),fullfile(pwd,'src','fluxes','ebal.m')));
copyfile(fullfile(Output_dir,'fluxes.bin'),[getenv('SCOPE_TEST') 'fluxes.bin']);
end

function replay(name,arm)
setenv('SCOPE_TEST',name);
s=load('initial.mat');
if startsWith(arm,'p')
    shifts=[-eps eps -1e-12 1e-12 -1e-8 1e-8 -1e-4 1e-4];
    ix=str2double(arm(2:end));
    s.meteo.u=s.meteo.u*(1+shifts(ix));
    fprintf('perturbed %s %.17g\n',name,s.meteo.u);
end
if strcmp(arm,'hist')
    if ~isfield(s.soil,'Tsold'),return;end
    s.soil.Tsold(1,:)=s.soil.Tsold(1,:)+0.1;
end
if strcmp(arm,'windLow'),s.meteo.u=.9*s.meteo.u;end
if strcmp(arm,'windHigh'),s.meteo.u=1.1*s.meteo.u;end
[iter,~,~,~,~,~,flux,~,~]=ebal(s.constants,s.options,s.rad,s.gap,s.meteo,s.soil,s.canopy,s.leafbio,s.k,s.xyt,s.integr);
fprintf('Fallback %s evaluations %d H %.16g LE %.16g\n',name,iter.counter,flux.Htot,flux.lEtot);
end
