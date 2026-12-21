# DecimalCheck

DecimalCheck checks DecimalAnnex’s `Decimal128` against a corpus sourced from:

* A. Sayed-Ahmed and H.A.H. Fahmy’s Cairo University decimal arithmetic tests
* IBM General Decimal Arithmetic decQuad tests (version 2.62)
* Intel Decimal Floating-Point Math Library tests (version 2.0 Update 5)

Run `Scripts/fetch.py` once to install the pinned corpus files under `Corpus/`.
Before each run, resolve dependencies with a fresh scratch directory to use
the latest commit on DecimalAnnex’s `main` branch.

```sh
Scripts/fetch.py
scratch=$(mktemp -d) &&
  rm -f Package.resolved &&
  swift package --scratch-path "$scratch" resolve &&
  swift run -c release DecimalCheck
```

To install and run just one suite, pass its name to `fetch.py` and `DecimalCheck`.

```sh
Scripts/fetch.py --suite ibm
scratch=$(mktemp -d) &&
  rm -f Package.resolved &&
  swift package --scratch-path "$scratch" resolve &&
  swift run -c release DecimalCheck --suite ibm
```

The [corpus sources](Scripts/corpus_sources.json) manifest lists the file names,
download URLs, and SHA-256 digests for each test suite. If a mirror is
unavailable, pass `--archive-dir /path/to/archives` to use local copies.
To use a custom directory for downloaded test suites, pass
`--destination /path/to/corpus` to `fetch.py` and `/path/to/corpus` as a
positional argument to `DecimalCheck`.

The checker exits unsuccessfully if it finds a mismatch, cannot read a required
file, or finds no test cases in a requested suite. Source errors and skipped
cases count toward the total number of cases but do not cause failure.

## Expected mismatches

* The Cairo University test suite has zero (0) expected mismatches.

* The IBM test suite has 27 expected mismatches. The affected `toSci` and
  `apply` test cases give decimal128 NaN payloads using bare suffixes such as
  `NaN123`, which are rejected by DecimalAnnex’s string initializer that
  expects parenthesized payloads such as `NaN(123)`.

* The Intel test suite has 83 expected mismatches. Of these, 69 involve
  NaN payloads in conversions between decimal and binary floating-point formats,
  11 are `from_string` test cases with inputs rejected by DecimalAnnex, and
  3 involve NaN payloads or status flags in `quantum`.

These expected mismatches don’t arise from deficiencies in DecimalAnnex’s
specification conformance and represent deliberate implementation choices.

The report also lists 3 malformed Cairo rows and 18 Intel `nextup` or `nextdown`
rows with an extra operand as source errors.

## Benchmarks

[Benchmarks](Benchmarks/README.md) is a standalone package that measures
`Decimal128` performance and compares it with `Foundation.Decimal`.
