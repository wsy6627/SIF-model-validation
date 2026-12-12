function run_pairs
% Working directory is the parent of pairs/. Run each arm from its own copy.
root = pwd;
pairs = dir(fullfile(root,'pairs'));
pairs = pairs([pairs.isdir] & ~ismember({pairs.name},{'.','..'}));
assert(~isempty(pairs));
failures = 0;
for i=1:numel(pairs)
    for arm={'original','candidate'}
        folder = fullfile(root,'pairs',pairs(i).name,arm{1});
        assert(~isfolder(fullfile(folder,'output')));
        cd(folder);
        diary('matlab.log');
        disp(version);
        try
            one_case;
        catch err
            disp(getReport(err,'extended','hyperlinks','off'));
            failures=failures+1;
            fclose('all');
        end
        diary off;
        cd(root);
    end
end
assert(failures==0);
end

function one_case
SCOPE;
assert(strcmpi(which('biochemical'),fullfile(pwd,'src','fluxes','biochemical.m')));
assert(strcmpi(which('biochemical_MD12'),fullfile(pwd,'src','fluxes','biochemical_MD12.m')));
assert(strcmpi(which('ebal'),fullfile(pwd,'src','fluxes','ebal.m')));
fprintf('NPQ_OPTION %d LITE %d MSCOPE %d\n',options.Fluorescence_model,options.lite,options.mSCOPE);
binary = fullfile(Output_dir,'binary64');
mkdir(binary);
copyfile(fullfile(Output_dir,'*.bin'),binary);
assert(numel(dir(fullfile(binary,'*.bin')))==23);
bin_to_csv(fnames,V,vmax,n_col,telmax,options);
fprintf('COMPLETE %d\n',telmax);
end
