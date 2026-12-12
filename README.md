# SCOPE soil interface experiment

Run the workflow manually against the pinned public SCOPE source. The four jobs use identical input trees and diagnostics. All include the layer mapping, direct absorption and soil net longwave corrections. The only experimental lines reconstruct the ground interface in RTMt_sb or RTMt_planck.

| Arm | Broadband boundary | Spectral boundary |
| --- | --- | --- |
| base | original | original |
| bulk | soil | original |
| spectral | original | soil |
| joint | soil | soil |

Each arm runs seven 30-step cases, an analytic black-sheet control and a wavelength-dependent ground control. All binary streams use little-endian doubles. See trace_boundary.m, iteration.txt and run_scope_probes.m for field order. No change to the solver, optical recursion or hemispherical conversion.
