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
    assert(strcmpi(which('RTMt_planck'),fullfile(pwd,'src','RTMs','RTMt_planck.m')));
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

function fixed_soil
% One black unit-LAI sheet gives an analytic downward flux. The ground is opaque.
c = define_constants;
s = define_bands;
nw = numel(s.wlS);
canopy = struct('nlayers',1,'LAI',1,'lidf',1);
leaf = struct('rho_thermal',0,'tau_thermal',0);
opt = struct('refl',zeros(1,nw),'tran',zeros(1,nw));
gap = struct('Ps',[0.5;0.25],'Po',[1;.4],'Pso',[.5;.1],'K',.6);
rad = struct('Xdd',zeros(1,nw),'Xsd',zeros(1,nw),'Xss',0,'vb',zeros(1,nw), ...
             'vf',zeros(1,nw),'rho_dd',zeros(1,nw),'tau_dd',zeros(1,nw));
fid = fopen('fixed.csv','w');
fprintf(fid,'r,leaf_K,shade_K,sun_K,D,U,net_shade,net_sun,leaf_shade,leaf_sun,top\n');
fspec = fopen('fixed-spectral.bin','w','ieee-le');
for r = [0 .02 .06 .10 1]
    soil.rs_thermal = r;
    soil.refl = repmat(r,nw,1);
    rad.R_dd = [zeros(1,nw);soil.refl'];
    rad.R_sd = rad.R_dd;
    for t = [280 300 320]
        for ts = [300 290 310;300 310 290]
            v = {t-c.C2K,t-c.C2K,ts(2)-c.C2K,ts(1)-c.C2K};
            out = RTMt_sb(c,rad,soil,leaf,canopy,gap,v{:},0);
            assert(abs(out.Emint(2) - c.sigmaSB*t^4) < 1e-10);
            a = [r,t,ts',out.Emint(2),out.Eplut(2),out.Rnhst,out.Rnust,out.Rnhct,out.Rnuct,out.Eoutte];
            fprintf(fid,[repmat('%.17g,',1,numel(a)-1),'%.17g\n'],a);
            sample_spectrum(fspec,s,rad,soil,opt,canopy,gap,v);
        end
    end
end
% Vary rs by band on the same black sheet. Its near side cannot reflect back onto the ground.
soil.refl(s.IwlT) = linspace(0,.20,numel(s.IwlT))';
rad.R_dd(2,:) = soil.refl';
rad.R_sd = rad.R_dd;
v = {300-c.C2K,300-c.C2K,310-c.C2K,290-c.C2K};
sample_spectrum(fspec,s,rad,soil,opt,canopy,gap,v);
fclose(fid);
fclose(fspec);
end

function sample_spectrum(f,s,rad,soil,opt,canopy,gap,v)
out = RTMt_planck(s,rad,soil,opt,canopy,gap,v{:});
it = s.IwlT;
fwrite(f,[s.wlT(:),reshape(soil.refl(it),[],1),out.Emint_(2,:)', ...
    out.Eplut_(2,:)',reshape(out.Eoutte_(it),[],1),reshape(out.Lot_(it),[],1)]','double');
end
