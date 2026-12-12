function aero_run
root = pwd;
plan = jsondecode(fileread(fullfile(root,'evidence','plan.json')));
runs = dir(fullfile(root,'cases'));
runs = runs([runs.isdir] & ~ismember({runs.name},{'.','..'}));
failures = 0;
for j = 1:numel(runs)
    for m = 1:numel(plan.arms)
        here = fullfile(runs(j).folder,runs(j).name,plan.arms{m});
        cd(here);
        diary('matlab.log');
        fprintf('SCOPE AERO %s %s %s %s\n',plan.edition,runs(j).name,plan.arms{m},version);
        try
            execute_scope;
            assert(strcmpi(which('resistances'),fullfile(here,'src','fluxes','resistances.m')));
            assert(strcmpi(which('ebal'),fullfile(here,'src','fluxes','ebal.m')));
            if ~strcmp(plan.arms{m},'bare')
                assert(isfile('aero.bin'));
            end
            if strcmp(runs(j).name,'timeseries')
                unit_checks;
                height_checks;
            end
        catch err
            disp(getReport(err,'extended','hyperlinks','off'));
            failures = failures+1;
            fclose('all');
        end
        diary off;
        cd(root);
    end
end
assert(failures==0);
end

function execute_scope
SCOPE;
if options.calc_vert_profiles
    save('snapshot.mat','profiles','-v7');
end
assert(isfile(fullfile(Output_dir,'fluxes.bin')));
fprintf('COMPLETE %d\n',telmax);
end

function unit_checks
c = define_constants;
canopy = struct('Cd',0.3,'LAI',1.37377633692966,'rwc',0,'hc',2,'CR',0.35,'CD1',20.6,'Psicor',0.2);
soil = struct('rbs',10,'CSSOIL',0.01);
[canopy.zo,canopy.d]=zo_and_d(soil,canopy,c);
fid=fopen('units.csv','w');
fprintf(fid,'L,U,scale,ustar,rai,rar,rac,raa\n');
for L = [-1e6 -500 -499.99 -30 -4 -2 -1 -0.5 -0.184181 -0.153641 0.02 0.5 1 2 4 20 499.99 500 1e6]
    for wind = [0.5 2 4]
        for scale = [1 100]
            cc = canopy;
            cc.hc=canopy.hc*scale;
            cc.zo=canopy.zo*scale;
            cc.d=canopy.d*scale;
            met=struct('z',10*scale,'u',wind*scale,'L',L*scale);
            s=soil;
            s.rbs=soil.rbs/scale;
            res=resistances(c,s,cc,met);
            fprintf(fid,'%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n',L,wind,scale,res.ustar,res.rai,res.rar,res.rac,res.raa);
        end
    end
end
fclose(fid);
end

function height_checks
c=define_constants;
canopy=struct('Cd',0.3,'LAI',1.37377633692966,'rwc',0,'hc',2,'CR',0.35,'CD1',20.6,'Psicor',0.2);
soil=struct('rbs',10,'CSSOIL',0.01);
fid=fopen('profile.csv','w');
fprintf(fid,'LAI,h,d,z0,z,L,U,ustar,rai,rar,rac,raa,Kh\n');
for lai=[1.37377633692966,3,6]
    canopy.LAI=lai;
    [canopy.zo,canopy.d]=zo_and_d(soil,canopy,c);
    for z=[5,10,20]
        for L=[-1e6 -500.01 -500 -499.99 -100 -30 -4 -2 -1 -0.5 -0.245298 -0.20153 -0.184181 -0.170304 -0.153641 -0.001 -1e-5 1e-5 0.001 0.02 0.5 1 2 4 20 100 499.99 500 500.01 1e6]
            for u=[0 0.15 0.29 0.3 0.31 0.5 1 2 4 8]
                met=struct('z',z,'u',u,'L',L);
                r=resistances(c,soil,canopy,met);
                fprintf(fid,'%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n',lai,canopy.hc,canopy.d,canopy.zo,z,L,u,r.ustar,r.rai,r.rar,r.rac,r.raa,r.Kh);
            end
        end
    end
end
fclose(fid);
end
