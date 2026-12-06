"""Measure the isolated effect of changing the main Brent iteration guard."""
from pathlib import Path
import sys

path = Path("cases/run/src/supporting/fixedp_brent_ari.m")
source = path.read_text()
guard = "while any( err_outside_tol )"
anchor = "if verbose, fprintf('Brent p/q"
if source.count(guard) != 1 or source.count(anchor) != 1:
    raise RuntimeError("Unexpected solver source")
if sys.argv[1] == "leaf-element":
    source = source.replace(guard, "while any(err_outside_tol(:))")
source = source.replace(anchor,
    "fprintf('SCOPE_LEAF %d %d %d %.17g\\n', numel(b), counter, nnz(err_outside_tol), max(abs(err2(:))));\n"+anchor)
path.write_text(source)
