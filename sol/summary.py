#!/usr/bin/env python3
"""Summarize per-trial kernel ratios from the comparator CSV."""

import csv
import json
import statistics
import sys
from collections import Counter, defaultdict


def summarize(path):
    shapes = defaultdict(lambda: defaultdict(dict))
    with open(path, newline="") as raw:
        for row in csv.DictReader(raw):
            key = row["suite"], int(row["rows"]), int(row["k"])
            trial, position, calls, elapsed = (
                int(row[field]) for field in ("trial", "position", "calls", "elapsed_ns")
            )
            kernels = shapes[key][trial]
            kernel = row["kernel"]
            if kernel in kernels or calls <= 0 or elapsed <= 0:
                raise ValueError(f"invalid sample {row}")
            kernels[kernel] = position, calls, elapsed

    if not shapes:
        raise ValueError("no samples")
    for (suite, rows, k), trials in shapes.items():
        if set(trials) != set(range(12)):
            raise ValueError(f"incomplete trials for {suite} {rows}x{k}")

        names = set(trials[0])
        if names not in ({"scalar", "auto"}, {"scalar", "auto", "avx2"}):
            raise ValueError(f"invalid kernel set {names}")
        if len({calls for kernels in trials.values() for _, calls, _ in kernels.values()}) != 1:
            raise ValueError(f"unmatched call counts for {suite} {rows}x{k}")
        positions = defaultdict(Counter)
        for kernels in trials.values():
            if set(kernels) != names or {value[0] for value in kernels.values()} != set(range(len(names))):
                raise ValueError(f"invalid execution order for {suite} {rows}x{k}")
            for name, (position, _, _) in kernels.items():
                positions[name][position] += 1
        if any(set(counts.values()) != {12 // len(names)} for counts in positions.values()):
            raise ValueError(f"unbalanced execution order for {suite} {rows}x{k}")

        for candidate, reference in (("auto", "scalar"), ("avx2", "scalar"), ("avx2", "auto")):
            if candidate not in names:
                continue
            samples = [trials[trial] for trial in range(12)]
            ratios = [sample[reference][2] / sample[candidate][2] for sample in samples]
            median = statistics.median(ratios)
            med_ns = lambda name: statistics.median(
                sample[name][2] / sample[name][1] for sample in samples
            )
            print(json.dumps(dict(
                suite=suite, rows=rows, k=k, candidate=candidate, reference=reference,
                candidate_median_ns=med_ns(candidate), reference_median_ns=med_ns(reference),
                paired_median_speedup=median,
                paired_speedup_mad=statistics.median(abs(ratio - median) for ratio in ratios),
                wins=sum(ratio > 1 for ratio in ratios),
                trials=len(ratios),
            )))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: summary.py RAW.csv")
    summarize(sys.argv[1])
