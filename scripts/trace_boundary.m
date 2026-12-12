function trace_boundary(k,rad,spectral,canopy,soil)
n = canopy.nlayers;
it = spectral.IwlT;
assert(isequal(size(rad.Emint_),[n+1 numel(it)]));
assert(isequal(size(rad.Eplut_),[n+1 numel(it)]));
assert(all(soil.refl(it) == soil.rs_thermal));
assert(all(rad.R_dd(end,it) == soil.rs_thermal));
f = fopen('boundary.bin','a','ieee-le');
% Header followed by broadband profiles and bottom-layer net radiation.
fwrite(f,[k;n;numel(it);rad.Lote;rad.Eoutte;rad.Emint(:);rad.Eplut(:); ...
          rad.Rnuct(end);rad.Rnhct(end);rad.Rnust;rad.Rnhst],'double');
% Full internal profiles and outgoing spectra, before any external signal is added.
fwrite(f,[rad.Emint_(:);rad.Eplut_(:);reshape(rad.Eoutte_(it),[],1);reshape(rad.Lot_(it),[],1)],'double');
fclose(f);
end
