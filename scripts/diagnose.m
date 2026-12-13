function diagnose
root=pwd;
cd(strtrim(fileread('analysis/entry.txt')));
setenv('SCOPE_TEST','');
diary('matlab.log');
fprintf('SCOPE_TEST %s\n',version);
errors=0;
try
    runbase;
catch exc
    disp(getReport(exc,'extended','hyperlinks','off')); errors=errors+1;
    fclose('all');
end
variants={'same','halfway','safe','pivot','continueSlow','safeMinus','safePlus','tightSafe','tightSafeMinus','tightSafePlus','tightPivot','tightPivotMinus','tightPivotPlus','tightSlow'};
for j=1:numel(variants)
    try
        setenv('SCOPE_TEST',variants{j});
        replay(variants{j});
    catch exc
        disp(getReport(exc,'extended','hyperlinks','off')); errors=errors+1;
        fclose('all');
    end
end
diary off;
cd(root);
assert(errors==0)
end
function runbase
SCOPE;
assert(strcmpi(which('ebal'),fullfile(pwd,'src','fluxes','ebal.m')));
assert(isfile('initial.mat'));
copyfile(fullfile(Output_dir,'fluxes.bin'),'fluxes.bin');
end
function replay(name)
s=load('initial.mat');
if strcmp(name,'hist')
    if ~isfield(s.soil,'Tsold'),return;end
    s.soil.Tsold(1,:)=s.soil.Tsold(1,:)+0.1;
end
if strcmp(name,'windLow'),s.meteo.u=.9*s.meteo.u;end
if strcmp(name,'windHigh'),s.meteo.u=1.1*s.meteo.u;end
[iter,~,~,~,~,~,flux,~,~]=ebal(s.constants,s.options,s.rad,s.gap,s.meteo,s.soil,s.canopy,s.leafbio,s.k,s.xyt,s.integr);
fprintf('Replay %s evaluations %d H %.16g LE %.16g\n',name,iter.counter,flux.Htot,flux.lEtot);
end
