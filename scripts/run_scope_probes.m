function run_scope_probes
root = pwd;
runs = dir(fullfile(root,'cases'));
runs = runs([runs.isdir] & ~ismember({runs.name},{'.','..'}));
for j = 1:numel(runs)
    cd(fullfile(runs(j).folder,runs(j).name));
    diary('matlab.log');
    disp(version);
    execute_scope;
    diary off;
    cd(root);
end
end

function execute_scope
SCOPE;
assert(telmax == 2 || telmax == 30);
assert(size(s4_trace,1) == telmax);
writematrix(s4_trace,'s4-input-trace.csv');
save('s4-snapshot.mat','mly','mly_ts','leafopt','rad','thermal','profiles','telmax','-v7');
binaryDir = fullfile(Output_dir,'binary64');
mkdir(binaryDir);
copyfile(fullfile(Output_dir,'*.bin'),binaryDir);
bin_to_csv(fnames,V,vmax,n_col,telmax,options);
end
