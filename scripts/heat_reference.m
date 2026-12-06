function heat_reference
root = pwd;
addpath(fullfile(root,'model','src','fluxes'),fullfile(root,'model','src','IO'), ...
        fullfile(root,'model','src','supporting'));
target = fullfile(root,'reference');
mkdir(target);
constants = define_constants;
soil = struct('CSSOIL',0.01,'rbs',10.);
canopy = struct('LAI',3.4,'hc',1.5,'CR',0.35,'CD1',20.,'Psicor',0.2,'Cd',0.3,'rwc',10.);
[canopy.zo,canopy.d] = zo_and_d(soil,canopy,constants);
meteo = struct('z',3.5,'u',2.4,'Ta',21.);
fid = fopen(fullfile(target,'heat.bin'),'w','ieee-le');
fwrite(fid,[canopy.zo;canopy.d],'double');
for L = [-1e6,-10,10]
    meteo.L = L;
    resistance = resistances(constants,soil,canopy,meteo);
    meteo.ustar = resistance.ustar;
    nextL = Monin_Obukhov(constants,meteo,125.);
    fwrite(fid,[resistance.ustar;resistance.Kh;resistance.uz0;resistance.rai;resistance.rar; ...
                resistance.rac;resistance.rws;resistance.raa;resistance.rawc;resistance.raws;nextL],'double');
end
[rss,rbs] = calc_rssrbs(0.25,canopy.LAI,soil.rbs);
fwrite(fid,[rss;rbs;Soil_Inertia0(800,1400,1.4);Soil_Inertia1(0.25)],'double');
e_to_q = constants.MH2O/constants.Mair/1000;
es_fun = @(T)6.107*10.^(7.5.*T./(237.3+T));
s_fun = @(es,T)es*2.3026*7.5*237.3./(237.3+T).^2;
[le,h,ec,cc,lambda,s] = heatfluxes(20,120,25,16,21,e_to_q,400,285,constants,es_fun,s_fun);
fwrite(fid,[le;h;ec;cc;lambda;s],'double');
fclose(fid);
end
