function direction_pairs
root = pwd;
runs = dir(fullfile(root,'pairs','*-*'));
failed = 0;
assert(~isempty(runs));
for j=1:numel(runs)
    cd(fullfile(runs(j).folder,runs(j).name));
    diary('matlab.log');
    disp(version);
    try
        execute_scope;
        assert(strcmpi(which('calc_brdf'),fullfile(pwd,'src','supporting','calc_brdf.m')));
    catch ME
        disp(getReport(ME,'extended','hyperlinks','off'));
        failed = failed+1;
    end
    diary off;
    cd(root);
end
assert(failed==0);
end

function execute_scope
SCOPE;
expected = jsondecode(fileread('run.json'));
assert(expected.steps==telmax);
mkdir('primary');
copyfile(fullfile(Output_dir,'*.bin'),'primary');
assert(numel(dir('primary/*.bin'))==23);
files=dir(fullfile(Output_dir,'directional','*.dat'));
writelines(string({files.name})',fullfile('primary','final_names.txt'));
fprintf('COMPLETE %d\n',telmax);
end
