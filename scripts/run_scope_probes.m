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
    if startsWith(runs(j).name,'uniform-sb-')
        fixed_black;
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

function fixed_black
% Prescribed black emitting sheet, unit projected area. No scattering.
c = define_constants;
s = define_bands;
n = numel(s.wlS);
z = zeros(1,n);
canopy = struct('nlayers',1,'LAI',1,'lidf',1);
leaf = struct('rho_thermal',0,'tau_thermal',0,'refl',z,'tran',z);
soil = struct('rs_thermal',0,'refl',z);
gap = struct('Ps',[0.5;0.25],'Po',[1;0],'Pso',[0.5;0],'K',1);
rad = struct('Xdd',z,'Xsd',z,'Xss',0,'R_sd',[z;z],'R_dd',[z;z], ...
             'rho_dd',z,'tau_dd',z,'vb',0,'vf',0);
fid = fopen('fixed.bin','w','ieee-le');
for T = 240:20:360
    t = T-c.C2K;
    sb = RTMt_sb(c,rad,soil,leaf,canopy,gap,t,t,t,t,1,s);
    sp = RTMt_planck(s,rad,soil,leaf,canopy,gap,t,t,t,t);
    assert(abs(sb.Eoutte-c.sigmaSB*T^4)<1e-10);
    v = [T;sb.Eoutte;sb.Lote;s.wlS(:);sb.Eoutte_(:);sb.Lot_(:);sp.Eoutte_(:);sp.Lot_(:)];
    assert(fwrite(fid,v,'double')==numel(v));
end
fclose(fid);
end
