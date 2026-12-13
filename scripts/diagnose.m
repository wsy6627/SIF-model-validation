function diagnose
root=pwd;
cd(strtrim(fileread('analysis/entry.txt')));
diary('matlab.log');fprintf('Drivers %s\\n',version);
variants={'same','lwUp','lwDown','swUp','swDown','early','late'};
if isfile('speed5.csv'), variants=[variants,{'speed5','dense'}];end
errors=0;
for j=1:numel(variants)
    try
        a=variants{j};
        setenv('SCOPE_TEST',a);
        copyfile([a '.csv'],fullfile('input','dataset FI','site.csv'),'f');
        if isfile([a '.txt']),copyfile([a '.txt'],'elapsed.txt','f');end
        execute;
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
