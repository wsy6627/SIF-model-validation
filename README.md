# SCOPE MATLAB validation

This repository runs the public [SCOPE MATLAB model](https://github.com/Christiaanvandertol/SCOPE) on MATLAB R2025b for Windows. Run **SCOPE MATLAB baseline** from GitHub Actions. Each job uploads the raw model output, copied parameters, MATLAB log, and source revision.

- `master-default` runs upstream `5ce7b76` with its original inputs.
- `master-batch` uses the same source and switches only the simulation mode to `0` to exercise the batch case layout used by the bundled verification data.
- `release-2.1` runs release `2.1` with its original inputs and installs Statistics and Machine Learning Toolbox for `nansum` in the release's verification routine.
