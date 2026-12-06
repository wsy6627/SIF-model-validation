function run_scope_probes
root = pwd;
runs = dir(fullfile(root, 'cases'));
runs = runs([runs.isdir] & ~ismember({runs.name}, {'.', '..'}));
set(groot, 'DefaultFigureVisible', 'off');
for k = 1:length(runs)
    cd(fullfile(runs(k).folder, runs(k).name));
    diary('matlab.log');
    fprintf('CASE %s\n', runs(k).name);
    disp(version);
    result = struct('case', runs(k).name, 'status', 'ok');
    try
        execute_scope;
    catch ME
        result.status = 'error';
        result.identifier = ME.identifier;
        result.message = ME.message;
        result.stack = ME.stack;
        disp(getReport(ME, 'extended', 'hyperlinks', 'off'));
    end
    fclose('all');
    fid = fopen('result.json','w');
    fprintf(fid,'%s\n',jsonencode(result,PrettyPrint=true));
    fclose(fid);
    diary off
    cd(root);
end
end

function execute_scope
SCOPE;
fprintf('SCOPE_COMPLETE %d steps\n', telmax);
available = intersect({'options','profiles','mly','mly_ts','telmax','n_col','vmax','directional','soil','xyt','canopy'}, who);
save('snapshot.mat', available{:}, '-v7');
binaryDir = fullfile(Output_dir,'binary64');
mkdir(binaryDir);
copyfile(fullfile(Output_dir,'*.bin'),binaryDir);
bin_to_csv(fnames,V,vmax,n_col,telmax,options);
end
