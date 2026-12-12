function run_xanthophyll
root = pwd;
runs = dir(fullfile(root,'paired'));
runs = runs([runs.isdir] & ~ismember({runs.name},{'.','..'}));
failed = 0;
for j = 1:numel(runs)
    cd(fullfile(runs(j).folder,runs(j).name));
    fprintf('RUN %s\n',runs(j).name);
    diary('matlab.log');
    disp(version);
    try
        execute_scope;
        assert(strcmpi(which('RTMz'),fullfile(pwd,'src','RTMs','RTMz.m')));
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
if options.calc_vert_profiles
    save('snapshot.mat','profiles','-v7');
end
binary = fullfile(Output_dir,'binary64');
mkdir(binary);
copyfile(fullfile(Output_dir,'*.bin'),binary);
bin_to_csv(fnames,V,vmax,n_col,telmax,options);
fprintf('COMPLETE %d\n',telmax);
end
