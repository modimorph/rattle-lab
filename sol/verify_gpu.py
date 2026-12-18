#!/usr/bin/env python3
"""Verify the GPU search and held-out timings using only the raw CSV."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from statistics import median


SHAPES = [(1024, 4096), (1027, 4097), (4096, 4096)]
CONFIGS = {1: (1, 1024, 4), 2: (2, 1024, 4), 3: (4, 512, 4), 4: (1, 4096, 8)}


def read_samples(path):
    samples = defaultdict(dict)
    with open(path, newline="") as raw:
        for line, record in enumerate(csv.reader(raw), 1):
            m, k, phase, trial, position, method, ns = map(int, record)
            slots = samples[m, k, phase]
            if ns <= 0 or (trial, position) in slots:
                raise ValueError(f"invalid sample on line {line}: {record}")
            slots[trial, position] = method, ns
    expected_phases = {(*shape, phase) for shape in SHAPES for phase in range(4)}
    if set(samples) != expected_phases:
        raise ValueError("unexpected shape or phase coverage")
    return samples


def phase_samples(slots, trial_count, methods):
    count = len(methods)
    if set(slots) != {(trial, position) for trial in range(trial_count)
                      for position in range(count)}:
        raise ValueError("unexpected trial or position coverage")

    positions = {method: Counter() for method in methods}
    times = {method: [] for method in methods}
    for trial in range(trial_count):
        offset = range(count) if (trial // count) % 2 == 0 else reversed(range(count))
        expected = [methods[(trial + step) % count] for step in offset]
        for position, expected_method in enumerate(expected):
            method, ns = slots[trial, position]
            if method != expected_method:
                raise ValueError(f"unexpected method {method} at trial {trial}, position {position}")
            positions[method][position] += 1
            times[method].append(ns)
    balanced = Counter({position: trial_count // count for position in range(count)})
    if any(observed != balanced for observed in positions.values()):
        raise ValueError("unbalanced timing positions")
    return times


def paired_summary(eager, tuned):
    ratios = [Fraction(a, b) for a, b in zip(eager, tuned, strict=True)]
    middle = median(ratios)
    return {
        "eager_median_ns": median(eager),
        "winner_median_ns": median(tuned),
        "paired_median_speedup": float(middle),
        "paired_speedup_mad": float(median(abs(ratio - middle) for ratio in ratios)),
        "wins": sum(ratio > 1 for ratio in ratios),
        "ties": sum(ratio == 1 for ratio in ratios),
        "trials": len(ratios),
    }


def verify(path):
    samples = read_samples(path)
    for m, k in SHAPES:
        training = phase_samples(samples[m, k, 0], 20, [0, *CONFIGS])
        scores = {method: median(times) for method, times in training.items()}
        winner = min(CONFIGS, key=scores.__getitem__)
        combined_eager, combined_tuned = [], []
        heldout = {}
        for phase in range(1, 4):
            times = phase_samples(samples[m, k, phase], 12, [0, winner])
            eager, tuned = times[0], times[winner]
            heldout[phase] = paired_summary(eager, tuned)
            combined_eager.extend(eager)
            combined_tuned.extend(tuned)
        yield {
            "rows": m, "k": k,
            "training_median_ns": scores,
            "frozen_winner": winner,
            "winner_config": CONFIGS[winner],
            "holdout_by_phase": heldout,
            "pooled_holdout": paired_summary(combined_eager, combined_tuned),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    args = parser.parse_args()
    for summary in verify(args.csv):
        print(json.dumps(summary))
