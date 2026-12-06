"""Derive the paired 160-sample soil blocks, or the detailed-leaf probe, from pinned SCOPE."""
import argparse
import csv
import math
from pathlib import Path
import random
import shutil


def design(count=320, seed=6627):
    rng = random.Random(seed)

    def strata(low, high):
        samples = [low + (high-low)*(i+rng.random())/count for i in range(count)]
        rng.shuffle(samples)
        return samples

    ranges = dict(LAI=(0.12, 7), Cab=(4, 98), Cca=(1, 25), Cdm=(0.001, 0.018),
                  Cw=(0.001, 0.035), Vcmax25=(8, 180), Rin=(25, 1050), Ta=(-2, 38),
                  tts=(1, 78), tto=(0, 70), psi=(0, 180), SMC=(0.04, 0.45))
    values = {name: strata(*bounds) for name, bounds in ranges.items()}
    rh = strata(0.2, 0.95)
    values["ea"] = [6.1078*math.exp(17.2694*t/(t+237.3))*h for t, h in zip(values["Ta"], rh)]
    types = []
    for _ in range(2):
        block = [0, 1]*(count//4)
        rng.shuffle(block)
        types.extend(block)
    values["Type"] = types
    return values


def prepare(source, dest, case):
    dest.mkdir(parents=True)
    shutil.copytree(source / "input", dest / "input")
    shutil.copy(source / "set_parameter_filenames.csv", dest)
    block = case.startswith("lhs-")
    index = 160 if case == "lhs-bsm" else 0
    values = design()
    path = dest / "input/input_data_latin_hypercube.csv"
    with path.open(newline="") as stream:
        rows = list(csv.reader(stream))
    missing = set(values) - {row[0] for row in rows}
    if missing:
        raise ValueError(f"Missing parameters: {missing}")
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        for key, *cells in rows:
            # Unvaried nuisance parameters use the same official first-sample values.
            data = ([format(x, ".15g") for x in values[key][index:index+160]]
                    if block and key in values else cells[:1])
            width = 160 if block else 1
            writer.writerow([key, *data, *([""] * (width-len(data)))])
    opts = dest / "input/setoptions.csv"
    overrides = {"verify": 0, "saveCSV": 0, "simulation": 0,
                 "soilspectrum": int(case == "lhs-bsm"), "lite": int(block)}
    with opts.open(newline="") as stream:
        rows = list(csv.reader(stream))
    if set(overrides) - {r[1] for r in rows if len(r)>1}:
        raise ValueError("Unexpected options table")
    with opts.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        for row in rows:
            if len(row)>1 and row[1] in overrides:
                row[0] = str(overrides[row[1]])
            writer.writerow(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("case", choices=["lhs-spectrum", "lhs-bsm", "leaf-slice", "leaf-element"])
    args = parser.parse_args()
    prepare(args.source, args.dest, args.case)
