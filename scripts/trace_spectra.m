function trace_spectra(k,rad,thermal,spectral,options)
% Prior to summation, record reflected, emitted and directional spectra.
v = [k;options.calc_planck;rad.Eoutte;rad.Lote;thermal.Tsu;thermal.Tsh; ...
     spectral.wlS(:);rad.Eout_(:);rad.Eoutte_(:);rad.Lot_(:)];
fid = fopen('trace.bin','a','ieee-le');
assert(fwrite(fid,v,'double')==numel(v));
fclose(fid);
end
