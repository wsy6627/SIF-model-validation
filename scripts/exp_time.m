function exp_time
root=pwd;
out=fullfile(root,'evidence');
plan=jsondecode(fileread(fullfile(out,'plan.json')));
name=['lhs-' plan.block];
order=[1 2 3;2 3 1;3 1 2;3 2 1;1 3 2;2 1 3];
f=fopen(fullfile(out,'platform.txt'),'w');
fprintf(f,'%s\n%s\n%s\n',version,computer,getenv('PROCESSOR_IDENTIFIER'));
fclose(f);
for r=1:6
    for slot=1:3
        arm=plan.arms{order(r,slot)};
        folder=fullfile(root,'cases',name,arm);
        cd(folder);
        fprintf('MEASURE %s %d %d\n',arm,r,slot);
        [times,here]=run_one();
        assert(isequal(size(times),[numel(plan.selected),6]));
        assert(all(isfinite(times),'all') && all(times>0,'all'));
        assert(strcmpi(which('RTMo'),fullfile(folder,'src','RTMs','RTMo.m')));
        assert(strcmpi(which('ebal'),fullfile(folder,'src','fluxes','ebal.m')));
        assert(~isfile('audit.bin') && ~isfile('optical.bin'));
        fn=fopen(fullfile(out,'times.bin'),'a','ieee-le');
        fwrite(fn,[repmat([r slot order(r,slot)],size(times,1),1),times]','double');
        fclose(fn);
        dest=fullfile(root,'bench',arm,num2str(r));
        mkdir(dest);
        copyfile(fullfile(here,'*.bin'),dest);
        cd(root);
    end
end
end

function [times,here]=run_one
SCOPE;
times=clock4;
here=Output_dir;
end
