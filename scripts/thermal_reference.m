function thermal_reference
root = pwd;
addpath(fullfile(root,'model','src','RTMs'),fullfile(root,'model','src','IO'), ...
        fullfile(root,'model','src','supporting'));
target = fullfile(root,'reference');
mkdir(target);
spectral = define_bands;
constants = define_constants;
canopy = struct('nlayers',3,'LAI',2.4,'lidf',leafangles(0.447,0.337));
gap = struct('Ps',[.86;.64;.45;.28],'Po',[.9;.7;.5;.35],'Pso',[.81;.52;.32;.19],'K',.59);
rad = struct;
rad.R_dd = repmat([.19;.16;.14;.12],1,numel(spectral.wlS));
rad.R_sd = repmat([.22;.18;.14;.13],1,numel(spectral.wlS));
rad.rho_dd = repmat([.08;.09;.10],1,numel(spectral.wlS));
rad.tau_dd = repmat([.8;.75;.68],1,numel(spectral.wlS));
rad.Xdd = repmat([.82;.81;.78],1,numel(spectral.wlS));
rad.Xsd = repmat([.045;.05;.063],1,numel(spectral.wlS));
rad.Xss = .8;
rad.vb = .017;
rad.vf = .029;
soil = struct('rs_thermal',.1,'refl',.1*ones(size(spectral.wlS)));
leaf = struct('rho_thermal',.013,'tau_thermal',.018);
leafopt = struct('refl',.013*ones(canopy.nlayers,numel(spectral.wlS)), ...
                 'tran',.018*ones(canopy.nlayers,numel(spectral.wlS)));
tsh = 23;
tsu = 30;
tch = [24;23;21];
for mode = [0 1]
    if mode == 0
        tcu = [27;26;23];
    else
        tcu = reshape(25+mod(0:13*36*3-1,37)*.1,13,36,3);
    end
    bulk = RTMt_sb(constants,rad,soil,leaf,canopy,gap,tcu,tch,tsu,tsh,1,spectral);
    spectral_out = RTMt_planck(spectral,rad,soil,leafopt,canopy,gap,tcu,tch,tsu,tsh);
    f=fopen(fullfile(target,sprintf('thermal_%d.bin',mode)),'w','ieee-le');
    fwrite(f,[bulk.Rnuct(:);bulk.Rnhct(:);bulk.Rnust;bulk.Rnhst;bulk.Eoutte;bulk.Lote; ...
              bulk.Emint(:);bulk.Eplut(:);bulk.Lot_(:);bulk.Eoutte_(:); ...
              spectral_out.Lot_(:);spectral_out.Eoutte_(:);spectral_out.Emint_(:);spectral_out.Eplut_(:)],'double');
    fclose(f);
end
end
