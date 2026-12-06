function canopy_reference
root = pwd;
addpath(fullfile(root,'model','src','RTMs'),fullfile(root,'model','src','IO'), ...
        fullfile(root,'model','src','supporting'));
target = fullfile(root,'reference');
mkdir(target);
spectral = define_bands;
constants = define_constants;
n = numel(spectral.wlS);
canopy = struct('nlayers',3,'LAI',2.4,'lidf',leafangles(0.447,0.337), ...
    'litab',[5:10:75 81:2:89]','lazitab',5:10:355,'nlazi',36,'nlincl',13, ...
    'Cv',.82,'hot',.035,'xl',(0:-1:-3)'/3);
angles = struct('tts',38,'tto',23,'psi',59);
meteo = struct('Ta',24,'Rin',600,'Rli',325);
wave = (0:n-1)/100;
layer = (1:3)';
soil = struct('refl',.12+.02*sin(wave(:)));
leafopt = struct('refl',.04+.012*layer+.025*sin(wave), ...
    'tran',.06+.01*layer+.019*cos(wave), ...
    'kChlrel',.32+.04*layer+.03*sin(wave(1:2001)), ...
    'kCarrel',.27-.02*layer+.02*cos(wave(1:2001)));
leafopt.reflZ = leafopt.refl + .0004*cos(wave);
leafopt.tranZ = leafopt.tran + .0007*sin(wave);
[e,i,j] = ndgrid(0:52,0:70,1:3);
leafopt.Mb = .0003+.0001*sin(e/20+i/43+j);
leafopt.Mf = .0002+.0001*cos(e/31+i/27+j);
for mode = [0 1 2]
    options = struct('lite',mode>0,'calc_vert_profiles',1);
    if mode == 0
        atmo = load_atmo(fullfile(root,'model','input','radiationdata','FLEX-S3_std.atm'),spectral.SCOPEspec);
        etau = reshape(.72+.001*mod(0:13*36*3-1,29),13,36,3);
    elseif mode == 1
        atmo = struct('Esun_',.53+sin(wave(:)).^2,'Esky_',.3+cos(wave(:)).^2);
        etau = [.78;.73;.79];
    else
        atmo = load_atmo(fullfile(root,'model','input','radiationdata','FLEX-S3_std.atm'),spectral.SCOPEspec);
        angles = struct('tts',34,'tto',34,'psi',0);
        meteo.Rin = -999;
        etau = [.78;.73;.79];
    end
    etah = [.82;.83;.84];
    [rad,gap,p] = RTMo(spectral,atmo,soil,leafopt,canopy,angles,constants,meteo,options);
    f = fopen(fullfile(target,sprintf('shortwave_%d.bin',mode)),'w','ieee-le');
    fwrite(f,[gap.k;gap.K;gap.Ps(:);gap.Po(:);gap.Pso(:);rad.Esun_(:);rad.Esky_(:);rad.refl(:); ...
              rad.Lo_(:);rad.rso(:);rad.rdo(:);rad.rsd(:);rad.rdd(:);rad.Eout_(:); ...
              rad.Emin_(:);rad.Eplu_(:);rad.Emins_(:);rad.Eplus_(:);rad.Emind_(:);rad.Eplud_(:); ...
              rad.Rnuc(:);rad.Pnu(:);rad.Pnu_Cab(:);rad.Rnu_Cab(:);rad.Pnu_Car(:);rad.Rnu_Car(:);rad.Rnu_PAR(:); ...
              rad.Rnhc(:);rad.Pnh(:);rad.Pnh_Cab(:);rad.Rnh_Cab(:);rad.Pnh_Car(:);rad.Rnh_Car(:);rad.Rnh_PAR(:); ...
              p.Pn1d(:);p.Pn1d_Cab(:);p.Pn1d_Car(:); ...
              rad.PAR;rad.EPAR;rad.Rnus;rad.Rnhs;rad.Eouto;rad.Eoutt;rad.Lot],'double');
    fclose(f);
    fluor = RTMf(constants,spectral,rad,soil,leafopt,canopy,gap,angles,etau,etah);
    f = fopen(fullfile(target,sprintf('fluorescence_%d.bin',mode)),'w','ieee-le');
    fwrite(f,[fluor.LoF_(:);fluor.EoutF_(:);fluor.LoF_sunlit(:);fluor.LoF_shaded(:); ...
              fluor.LoF_scattered(:);fluor.LoF_soil(:);fluor.Femleaves_(:);fluor.EoutF;fluor.LoutF; ...
              fluor.F685;fluor.wl685;fluor.F740;fluor.wl740;fluor.F684;fluor.F761],'double');
    fclose(f);
    pigment = RTMz(constants,spectral,rad,soil,leafopt,canopy,gap,angles,etau,etah);
    f = fopen(fullfile(target,sprintf('pigment_%d.bin',mode)),'w','ieee-le');
    fwrite(f,[pigment.Lo_(:);pigment.rso(:);pigment.rdo(:);pigment.refl(:);pigment.Eout_(:)],'double');
    fclose(f);
end
end
