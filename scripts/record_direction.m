function record_direction(k,d,a,s,soil,outputdir)
% Full-precision record independent of the two-decimal output file name.
folder = fullfile('audit',sprintf('%03d',k));
mkdir(folder);
n = numel(d.tto);
history = [];
if isfield(soil,'Tsold'), history = soil.Tsold(:); end
f = fopen(fullfile(folder,'spectra.f64'),'wb','ieee-le');
assert(f>=0);
fwrite(f,[k;n;a.tts;numel(history);history;s.wlS(:);s.wlF(:);s.wlT(:)],'double');
fwrite(f,[d.tto(:),d.psi(:)]','double');
for field = {'refl_','rso_','LoF_','Lot_'}
    data = d.(field{1});
    assert(size(data,2)==n);
    fwrite(f,data,'double');
end
assert(fclose(f)==0);
suffix = sprintf(' (SunAngle %2.2f degrees).dat',a.tts);
for prefix = {'Angles','refl','rso','Fluorescence','Thermal radiances'}
    p = fullfile(outputdir,'Directional',[prefix{1} suffix]);
    assert(isfile(p));
    copyfile(p,folder);
end
fprintf('DIRECTION %d %.17g %d\n',k,a.tts,n);
end
