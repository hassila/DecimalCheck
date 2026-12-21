# Benchmarks

This standalone package benchmarks DecimalAnnex’s `Decimal128` using
[ordo-one/benchmark](https://github.com/ordo-one/benchmark), with comparison
rows for `Foundation.Decimal`. It depends on `DecimalCore` with only the
`FoundationInterop` trait enabled, so it doesn’t build the `#Decimal128` macro
or swift-syntax.

## Running

As with DecimalCheck, resolve dependencies with a fresh scratch directory to
use the latest commit on DecimalAnnex’s `main` branch:

```sh
cd Benchmarks
scratch=$(mktemp -d) &&
  rm -f Package.resolved &&
  swift package --scratch-path "$scratch" resolve &&
  swift package --scratch-path "$scratch" benchmark
```

`--filter` takes a regular expression that must match the whole benchmark name,
for example `--filter 'Divide.*'`. Record the DecimalAnnex commit benchmarked
with the results:

```sh
grep -A5 '"decimalannex"' Package.resolved | grep revision
```

The default run measures wall clock and instructions. Malloc counters are off
because their hooks add to wall clock; count allocations in a separate run:

```sh
swift package benchmark --metric mallocCountTotal
```

To compare two states of the library, store a baseline and compare against it:

```sh
swift package --allow-writing-to-package-directory benchmark \
  baseline update before
# ...change the library...
swift package benchmark baseline compare before
```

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

Choices the description leaves open (all draws uniform), which are constants
at the top of `DecimalBenchmarks.swift` along with the other parameters:

* Cents have coefficients 1 through 3,000,000 (0.01 through 30,000.00), as
  in an earlier dataset described in xwu/DecimalAnnex#1; whole numbers are
  1 through 1,000,000.
* A fraction has `p` decimal places, 2 through 8, and a coefficient
  1 through 10^`p` − 1.
* A wide significand has a leading digit 1 through 9 and remaining digits
  0 through 9.
* Each value is negative with probability 1/2; none is zero.
* Values come from a SplitMix64 generator with fixed seeds, so every run with
  the same Swift toolchain uses the same operands.

`Foundation.Decimal` operands are converted from the same values with
`Decimal(_:)`. In the wide pool, Foundation can’t represent all of the 1/64
tail: 484 operands become NaN, 513 become zero, and 4 are rounded. So the wide
Foundation rows differ in 1,989 of 65,536 operand pairs, including 513 zero
divisors.

## Reading the results

Each benchmark iteration processes the next 4,096 operands of the pool, so the
reported wall clock and instruction counts are for **4,096 operations**.
`Scripts/summarize.py` prints median nanoseconds and instructions per
operation, and the change between two exports:

```sh
swift package --allow-writing-to-directory /tmp/results benchmark \
  --format histogramPercentiles --path /tmp/results/before
# ...change the library and export to /tmp/results/after...
python3 Scripts/summarize.py /tmp/results/before /tmp/results/after
```

The `Loop overhead` row measures the loop and passing an operand to `blackHole`
alone, as a rough reference for the measurement overhead included in the other
rows.

On Linux, instruction counts require access to hardware performance counters
(`perf_event_paranoid`).

## Example results

Measured on an Apple M5 Max with macOS 27.3, Swift 6.4.4, and DecimalAnnex
`bb4fad6` on 2026-12-21. Each value is the median of three runs, which
differed by at most 8%. `Foundation.Decimal` is considerably faster on macOS 27
than on earlier releases; for its wide column, see the operands it can’t
represent under [Operands](#operands).

| ns/op | Everyday | Wide | Foundation,<br>everyday | Foundation,<br>wide |
|:---|---:|---:|---:|---:|
| Add | 2.1 | 12.4 | 96.8 | 179.7 |
| Subtract | 2.1 | 12.6 | 100.1 | 183.4 |
| Multiply | 1.5 | 10.2 | 84.0 | 350.5 |
| Divide | 7.4 | 14.9 | 243.0 | 379.7 |
| Fused multiply-add | 3.0 | 30.8 | — | — |
| Square root | 21.0 | 22.3 | — | — |
| IEEE remainder | 2.5 | 15.1 | — | — |
| Round to integer, ties away | 1.7 | 4.1 | 61.7 | 198.1 |
| Convert text to decimal | 11.8 | 26.0 | 169.2 | — |
| Convert decimal to text | 13.1 | 52.6 | 318.5 | — |

| ns/op | Everyday |
|:---|---:|
| Equal | 1.4 |
| Less than | 1.5 |
| Quantize product to 0.01 | 3.7 |
| Truncating remainder | 2.5 |
| Convert decimal to Int | 6.9 |
| Convert Int to decimal | 0.6 |
| Convert decimal to Double | 6.0 |
| Convert Double to decimal, shortest | 18.3 |
| Loop overhead | 0.6 |

Counted in a separate run with `--metric mallocCountTotal`, only these rows
allocate:

| Operation | Mallocs/op (p90) |
|:---|---:|
| Convert decimal to text (wide) | 1.00 |
| Foundation subtract (wide) | 0.34 |
| Foundation add (wide) | 0.34 |
| Foundation divide (wide) | 0.13 |
| Foundation multiply (wide) | 0.02 |
