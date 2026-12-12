function run_scope_probes
root = pwd;
runs = dir(fullfile(root,'cases'));
runs = runs([runs.isdir] & ~ismember({runs.name},{'.','..'}));
for j = 1:numel(runs)
    cd(fullfile(runs(j).folder,runs(j).name));
    diary('matlab.log');
    disp(version);
    execute_scope;
    assert(strcmpi(which('RTMt_sb'),fullfile(pwd,'src','RTMs','RTMt_sb.m')));
    if startsWith(runs(j).name,'uniform-')
        fixed_soil;
    end
    diary off;
    cd(root);
end
end

function execute_scope
SCOPE;
assert(telmax==30);
binaryDir = fullfile(Output_dir,'binary64');
mkdir(binaryDir);
copyfile(fullfile(Output_dir,'*.bin'),binaryDir);
assert(numel(dir(fullfile(binaryDir,'*.bin'))) == 23);
bin_to_csv(fnames,V,vmax,n_col,telmax,options);
end
