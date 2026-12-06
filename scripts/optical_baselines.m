function optical_baselines
root = pwd;
addpath(fullfile(root,'model','src','RTMs'),fullfile(root,'model','src','IO'), ...
        fullfile(root,'model','src','supporting'));
target = fullfile(root,'reference');
mkdir(target);
diary(fullfile(target,'matlab.log'));
disp(version);
grid = define_bands;
data = load(fullfile(root,'model','input','fluspect_parameters','Optipar2021_ProspectPRO_CX.mat'));
s = struct('BSMBrightness',0.5,'BSMlat',25,'BSMlon',45,'SMC',0.25);
emp = struct('SMC',25,'film',0.015);
f = fopen(fullfile(target,'soil_water.bin'),'w','ieee-le');
fwrite(f,BSM(s,data.optipar,emp),'double');
s.SMC = 0.05;
fwrite(f,BSM(s,data.optipar,emp),'double');
fclose(f);
atmo_dir = fullfile(root,'model','input','radiationdata');
a = load_atmo(fullfile(atmo_dir,'FLEX-S3_std.atm'),grid.SCOPEspec);
b = load_atmo(fullfile(atmo_dir,'example_rad_file.csv'),grid.SCOPEspec);
f = fopen(fullfile(target,'atmosphere.bin'),'w','ieee-le');
fwrite(f,[a.M(:);b.Esun_(:);b.Esky_(:)],'double');
fclose(f);
[status,reason] = system('git apply --unidiff-zero --ignore-space-change --directory=model -- scripts/S9.patch');
assert(status == 0, '%s', reason);
copyfile(fullfile(root,'scripts','S9.patch'),target);
cd(fullfile(root,'model'));
execute_cases;
diary off;
end

function execute_cases
file = fullfile('input','input_data_latin_hypercube.csv');
opts = fullfile('input','setoptions.csv');
source = fileread(file);
options = fileread(opts);
short = regexprep(source,'(?m)^endDOY,20300101(?=,)','endDOY,20200102');
fid = fopen(file,'w'); fprintf(fid,'%s',short); fclose(fid);
fid = fopen(opts,'w'); fprintf(fid,'%s',regexprep(options,'(?m)^1,verify','0,verify')); fclose(fid);
SCOPE;
assert(telmax == 2);
movefile(Output_dir,fullfile('..','reference','positive_fqe'));
file = fullfile('input','input_data_latin_hypercube.csv');
source = fileread(file);
zero = regexprep(source,'(?m)^fqe,0\.01(?=,)','fqe,0');
assert(~strcmp(source,zero));
fid = fopen(file,'w'); fprintf(fid,'%s',zero); fclose(fid);
SCOPE;
assert(telmax == 2);
assert(all(leafopt.Mb == 0,'all') && all(leafopt.Mf == 0,'all'));
assert(all(rad.LoF_ == 0) && all(isnan(rad.sigmaF)));
movefile(Output_dir,fullfile('..','reference','zero_fqe'));
end
