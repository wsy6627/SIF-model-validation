function run09
root=pwd; cases=dir('pairs'); failed=0;
for j=1:numel(cases)
    if ~cases(j).isdir || startsWith(cases(j).name,'.'), continue; end
    cd(fullfile(cases(j).folder,cases(j).name))
    diary('matlab.log'); disp(version); disp(pwd)
    try
        runone09;
        assert(strcmpi(which('fluspect_mSCOPE'),fullfile(pwd,'src','RTMs','fluspect_mSCOPE.m')))
    catch ME
        disp(getReport(ME,'extended','hyperlinks','off'))
        failed=failed+1;
        fclose('all');
    end
    diary off
    cd(root)
end
assert(failed==0)
end
function runone09
SCOPE;
assert(telmax==30)
fprintf('COMPLETE %d\n',telmax)
end
