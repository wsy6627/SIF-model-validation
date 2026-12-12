function trace_layers(k,rad,gap,spectral,atmo,soil,leafopt,canopy,angles,constants,meteo,options)
assert(options.lite == 1);
options.lite = 0;
[fullRad,fullGap] = RTMo(spectral,atmo,soil,leafopt,canopy,angles,constants,meteo,options);
assert(isequal(gap.Ps,fullGap.Ps) && isequaln(rad.refl,fullRad.refl));
sun = {'Rnuc','Pnu','Pnu_Cab','Rnu_Cab','Pnu_Car','Rnu_Car','Rnu_PAR'};
shade = {'Rnhc','Pnh','Pnh_Cab','Rnh_Cab','Pnh_Car','Rnh_Car','Rnh_PAR'};
nl = canopy.nlayers;
A = [repmat(k,nl,1),(1:nl)',repmat(canopy.LAI/nl,nl,1),reshape(gap.Ps(1:nl),[],1)];
for i = 1:numel(sun)
    u = rad.(sun{i});
    h = rad.(shade{i});
    f = fullRad.(sun{i});
    assert(isequal(size(u),[nl,1]) && isequal(size(h),[nl,1]));
    assert(isequal(size(f),[13,36,nl]) && isequal(h,fullRad.(shade{i})));
    A = [A,u,h,meanleaf(canopy,f,'angles')]; %#ok<AGROW>
end
assert(all(isfinite(A(:))));
file = fopen('layer-absorption.csv','a');
fprintf(file,[repmat('%.17g,',1,size(A,2)-1),'%.17g\n'],A.');
fclose(file);
file = fopen('optical-reflectance.bin','a','ieee-le');
fwrite(file,rad.refl(:),'double');
fclose(file);
end
