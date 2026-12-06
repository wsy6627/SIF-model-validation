function run_scope_probes
root = pwd;
runs = dir(fullfile(root,'cases'));
runs = runs([runs.isdir] & ~ismember({runs.name},{'.','..'}));
for k=1:numel(runs)
    cd(fullfile(runs(k).folder,runs(k).name));
    execute_scope;
    cd(root);
end
end

function execute_scope
SCOPE;
if options.calc_vert_profiles
    save('snapshot.mat','profiles','-v7');
end
fclose('all');
binary = fullfile(Output_dir,'binary64');
mkdir(binary);
copyfile(fullfile(Output_dir,'*.bin'),binary);
bin_to_csv(fnames,V,vmax,n_col,telmax,options);
end
