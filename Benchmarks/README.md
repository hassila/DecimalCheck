# Benchmarks

This standalone package benchmarks DecimalAnnex’s `Decimal128` using
[ordo-one/benchmark](https://github.com/ordo-one/benchmark), with comparison
rows for `Foundation.Decimal`. It depends on `DecimalCore` with only the
`FoundationInterop` trait enabled, so it doesn’t build the `#Decimal128` macro
or swift-syntax.

## Running

To benchmark the latest commit on DecimalAnnex’s `main` branch, resolve
dependencies with a fresh scratch directory, as with DecimalCheck, so that no
cached checkout of an older commit is used; note the commit benchmarked:

```sh
cd Benchmarks
scratch=$(mktemp -d)
rm -f Package.resolved
swift package --scratch-path "$scratch" resolve
grep -A5 '"decimalannex"' Package.resolved | grep revision
```

Then export a timing run and a run that counts allocations, and summarize
them per operation:

```sh
results=$(mktemp -d)
swift package --scratch-path "$scratch" --allow-writing-to-directory "$results" benchmark --format histogramPercentiles --path "$results/time"
swift package --scratch-path "$scratch" --allow-writing-to-directory "$results" benchmark --metric mallocCountTotal --format histogramPercentiles --path "$results/malloc"
python3 Scripts/summarize.py "$results/time"
python3 Scripts/summarize.py "$results/malloc"
```

The first summary gives median nanoseconds and instructions per operation; the
second gives mallocs per operation at the 90th percentile. Malloc counters are
left out of the timing run because their hooks add to wall clock.

On a quiet machine, timing runs agree within a few percent. If a run looks
off, for example because the machine was busy, export more runs and pass them
separated by commas, as in `"$results/time,$results/time2"`; `summarize.py`
then reports the median across them.

`--filter` takes a regular expression that must match the whole benchmark name,
for example `--filter 'Divide.*'`.

To compare two states of the library while working on it, point the package
at a local checkout of DecimalAnnex and use the default build directory, so
that only what changed is rebuilt:

```sh
swift package edit DecimalAnnex --path /path/to/DecimalAnnex
```

For a quick loop, store a baseline and compare against it with the benchmark
package itself, which reports values per batch of 4,096 operations:

```sh
swift package --allow-writing-to-package-directory benchmark baseline update before
# ...change the library...
swift package benchmark baseline compare before
```

For per-operation figures, export runs before and after the change and pass
both to `summarize.py`, which adds the change between them:

```sh
results=$(mktemp -d)
swift package --allow-writing-to-directory "$results" benchmark --format histogramPercentiles --path "$results/before"
# ...change the library...
swift package --allow-writing-to-directory "$results" benchmark --format histogramPercentiles --path "$results/after"
python3 Scripts/summarize.py "$results/before" "$results/after"
```

When done, run `swift package unedit DecimalAnnex` to return to DecimalAnnex’s
`main` branch.

## Operands

The operands follow the description under the benchmark tables in
[DecimalAnnex’s README](https://github.com/xwu/DecimalAnnex#readme).
Each pool has 65,536 signed values `a`; `b` and `c` are independently shuffled
copies of `a`. Binary operations use `a` and `b`, fused multiply-add computes
`a * b + c`, and square root uses the magnitude of `a`.

* *Everyday* operands are amounts in cents (50%), whole numbers (25%), and
  fractions of magnitude less than one with 2–8 decimal places (25%).
* *Wide* operands, in rows marked `(wide)`, have 17–34 significand digits.
  In 7/8 of draws, the adjusted exponent is sampled uniformly from −6 through
  +16; in 7/64, from −24 through +64; and in 1/64, the quantum exponent is
  sampled uniformly from −6176 through +6111.

The ranges that the description leaves open follow xwu’s harness
(xwu/DecimalCheck#1) and are defined at the top of `DecimalBenchmarks.swift`;
all draws are uniform:

* Cents have coefficients 1 through 1,000,000 (0.01 through 10,000.00).
* Whole numbers are 1 through 100 in 7/8 of draws and 101 through 10,000 in
  the remaining 1/8.
* A fraction has `p` decimal places, 2 through 8, and a coefficient
  1 through 10^`p` − 1.
* A wide significand has first and last digits 1 through 9 and other digits
  0 through 9.

Each value is negative with probability 1/2, and none is zero. Values come
from a SplitMix64 generator with fixed seeds, so every run with the same Swift
toolchain uses the same operands.

The `Foundation.Decimal` rows use pools drawn the same way but keeping only
values that `Decimal(exactly:)` accepts, because Foundation can’t represent
much of the wide pool’s 1/64 tail.

## Reading the results

Each benchmark iteration processes the next 4,096 operands of the pool, so the
values that the benchmark package itself prints or exports are for
**4,096 operations**; `summarize.py` divides them by 4,096.

The `Loop overhead` row measures the loop and passing an operand to `blackHole`
alone, as a rough reference for the measurement overhead included in the other
rows.

On Linux, instruction counts require access to hardware performance counters
(`perf_event_paranoid`).

## Example results

Measured on an Apple M5 Max with macOS 27.3, Swift 6.4.4, and DecimalAnnex
`bb4fad6` on 2026-12-22, as described under [Running](#running). Each time is
the median of three runs’ p50 nanoseconds per operation. `Foundation.Decimal`
is considerably faster on macOS 27 than on earlier releases.

| ns/op (p50) | Everyday | Wide | Foundation,<br>everyday | Foundation,<br>wide |
|:---|---:|---:|---:|---:|
| Add | 2.1 | 12.4 | 96.7 | 185.5 |
| Subtract | 2.1 | 12.4 | 100.4 | 188.1 |
| Multiply | 1.7 | 10.2 | 81.5 | 363.7 |
| Divide | 7.4 | 15.0 | 286.2 | 392.0 |
| Fused multiply-add | 2.8 | 30.6 | — | — |
| Square root | 19.5 | 22.0 | — | — |
| IEEE remainder | 2.5 | 15.1 | — | — |
| Round to integer, ties away | 1.6 | 4.1 | 61.0 | 201.0 |
| Convert text to decimal | 10.4 | 25.6 | 145.0 | — |
| Convert decimal to text | 11.6 | 53.0 | 266.5 | — |

| ns/op (p50) | Everyday |
|:---|---:|
| Equal | 1.4 |
| Less than | 1.5 |
| Quantize product to 0.01 | 3.6 |
| Truncating remainder | 2.5 |
| Convert decimal to Int | 6.8 |
| Convert Int to decimal | 0.6 |
| Convert decimal to Double | 5.9 |
| Convert Double to decimal, shortest | 18.0 |
| Loop overhead | 0.6 |

Counted in a separate run with `--metric mallocCountTotal`, these rows have
nonzero mallocs per operation at p90; the others have none:

| Operation | Mallocs/op (p90) |
|:---|---:|
| Convert decimal to text (wide) | 1.00 |
| Foundation add (wide) | 0.34 |
| Foundation subtract (wide) | 0.34 |
| Foundation divide (wide) | 0.11 |
