"""Summarize benchmark results per operation: median nanoseconds and
instructions, and mallocs at the 90th percentile, for the metrics exported.

Each benchmark iteration processes a batch of operations (see `batchSize` in
DecimalBenchmarks.swift), so the per-iteration values that
`swift package benchmark --format histogramPercentiles` exports are divided by
the batch size.

Usage: python3 Scripts/summarize.py RUNS [RUNS]

RUNS is an export directory, or several separated by commas, in which case
each value is the median across them. Given two RUNS, the second is compared
with the first.
"""

import glob
import os
import re
import statistics
import sys

BATCH_SIZE = 4096
# Exported metric, column label, format of a per-operation value, and the
# percentile reported.
METRICS = (("wallClock", "ns", "%.2f", "50"),
           ("instructions", "instructions", "%.0f", "50"),
           ("mallocCountTotal", "mallocs p90", "%.2f", "90"))


def load(directory):
    """Returns {benchmark name: {metric: value per operation}}."""
    pattern = os.path.join(directory, "*.histogram.percentiles.tsv")
    paths = glob.glob(pattern)
    if not paths:
        sys.exit("No exported results in %s" % directory)
    results = {}
    for path in paths:
        match = re.match(
            r"(.+?)\.DecimalBenchmarks\.(.+)\.(\w+)\.histogram\.percentiles"
            r"\.tsv$",
            os.path.basename(path))
        percentiles = {m: p for m, _, _, p in METRICS}
        if not match or match.group(3) not in percentiles:
            continue
        # Exported file names have underscores in place of spaces.
        name = match.group(2).replace("_", " ")
        metric = match.group(3)
        if metric in results.get(name, {}):
            sys.exit("More than one export of %s in %s (more than one "
                     "baseline?)" % (name, directory))
        with open(path) as file:
            header = next(file)
            if metric == "wallClock" and "(ns)" not in header:
                sys.exit("Expected wall clock in nanoseconds in %s" % path)
            if metric != "wallClock" and re.search(r"\([KMGTP]\) \*$",
                                                   header.strip()):
                sys.exit("Expected unscaled counts in %s" % path)
            for line in file:
                percentile, value = line.split("\t")
                if percentile == percentiles[metric]:
                    results.setdefault(name, {})[metric] = (
                        int(value) / BATCH_SIZE)
        if metric not in results.get(name, {}):
            sys.exit("No percentile %s in %s" % (percentiles[metric], path))
    if not results:
        sys.exit("No benchmark results in %s" % directory)
    return results


def load_runs(runs):
    """Returns load() of each comma-separated directory, as medians."""
    directories = runs.split(",")
    data = [load(directory) for directory in directories]
    for directory, d in zip(directories[1:], data[1:]):
        if ({(n, m) for n in d for m in d[n]}
                != {(n, m) for n in data[0] for m in data[0][n]}):
            sys.exit("%s and %s don't have the same benchmarks and metrics"
                     % (directories[0], directory))
    results = {}
    for name in set().union(*data):
        for metric, _, _, _ in METRICS:
            values = [d[name][metric] for d in data
                      if metric in d.get(name, {})]
            if values:
                results.setdefault(name, {})[metric] = (
                    statistics.median(values))
    return results


def run_label(runs):
    return "+".join(os.path.basename(d.rstrip("/")) for d in runs.split(","))


def cell(value, format):
    return format % value if value is not None else "-"


def change(before, after):
    if before is None or after is None:
        return "-"
    if before == 0:
        return "+0.0%" if after == 0 else "new"
    return "%+.1f%%" % (100 * (after / before - 1))


def main(directories):
    data = [load_runs(runs) for runs in directories]
    labels = [run_label(runs) for runs in directories]
    # The metrics exported in every directory given.
    metrics = [m for m in METRICS
               if all(any(m[0] in row for row in d.values()) for d in data)]
    if not metrics:
        sys.exit("No metric exported in every directory given")
    header = ["Operation"]
    for label in labels:
        header += ["%s %s" % (title, label) for _, title, _, _ in metrics]
    if len(data) == 2:
        header += ["change in " + title for _, title, _, _ in metrics]
    print("| " + " | ".join(header) + " |")
    print("|---" + "|---:" * (len(header) - 1) + "|")
    names = sorted(set().union(*data),
                   key=lambda n: (n.startswith("Foundation"), "(wide)" in n, n))
    for name in names:
        rows = [d.get(name, {}) for d in data]
        cells = [name]
        for row in rows:
            cells += [cell(row.get(m), format) for m, _, format, _ in metrics]
        if len(rows) == 2:
            cells += [change(rows[0].get(m), rows[1].get(m))
                      for m, _, _, _ in metrics]
        print("| " + " | ".join(cells) + " |")


if __name__ == "__main__":
    if not 1 <= len(sys.argv) - 1 <= 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
