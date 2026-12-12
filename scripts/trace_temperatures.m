function trace_temperatures(k,thermal)
n = numel(thermal.Tcu);
assert(numel(thermal.Tch) == n);
A = [repmat(k,n,1),(1:n)',thermal.Tcu(:),thermal.Tch(:)];
file = fopen('layer-temperatures.csv','a');
fprintf(file,'%d,%d,%.17g,%.17g\n',A.');
fclose(file);
end
