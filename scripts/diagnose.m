function diagnose
root=pwd;
cd(strtrim(fileread('analysis/entry.txt')));
diary('matlab.log');fprintf('HF %s\n',version);
errors=0;
for v={'prior','guard','recover','keep','line','machine'}
    try
        setenv('SCOPE_TEST',v{1});execute;
    catch exc
        disp(getReport(exc,'extended','hyperlinks','off'));errors=errors+1;fclose('all');
    end
end
diary off;cd(root);assert(errors==0)
end
function execute
SCOPE;
copyfile(fullfile(Output_dir,'fluxes.bin'),[getenv('SCOPE_TEST') 'fluxes.bin']);
end
