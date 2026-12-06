"""Save live layer temperatures after energy balance without changing model state."""
from pathlib import Path
import sys

model = Path("model")
opts = model/"input/setoptions.csv"
s = opts.read_text().replace("1,verify", "0,verify").replace("1,saveCSV", "0,saveCSV")
if sys.argv[1] == "batch":
    s = s.replace("1,simulation", "0,simulation")
opts.write_text(s)
path = model/"SCOPE.m"
source = path.read_text()
anchor = "    %% write output"
if source.count(anchor) != 1:
    raise ValueError("Unexpected SCOPE loop")
trace = """    if k == 1
        tfile = fopen('leaf-temperatures.csv','w');
        fprintf(tfile,'step,layer,Tcu,Tch\\n');
    end
    assert(numel(thermal.Tcu)==numel(thermal.Tch));
    trows = [repmat(k,numel(thermal.Tch),1), (1:numel(thermal.Tch))', thermal.Tcu(:), thermal.Tch(:)];
    fprintf(tfile,'%d,%d,%.17g,%.17g\\n',trows');
    if k == telmax, fclose(tfile); end
"""
path.write_text(source.replace(anchor,trace+anchor))
