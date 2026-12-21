// swift-tools-version: 6.4

import PackageDescription

let package = Package(
  name: "Benchmarks",
  platforms: [
    .macOS(.v26),
  ],
  dependencies: [
    // The explicit trait list disables the default 'Macros' trait, as the
    // macro isn't benchmarked, and enables conversion to 'Foundation.Decimal'
    // for the comparison rows.
    .package(
      url: "https://github.com/xwu/DecimalAnnex.git",
      branch: "main",
      traits: ["FoundationInterop"]),
    .package(
      url: "https://github.com/ordo-one/benchmark.git",
      from: "1.36.0"),
  ],
  targets: [
    .executableTarget(
      name: "DecimalBenchmarks",
      dependencies: [
        .product(name: "DecimalCore", package: "DecimalAnnex"),
        .product(name: "Benchmark", package: "benchmark"),
      ],
      path: "Benchmarks/DecimalBenchmarks",
      plugins: [
        .plugin(name: "BenchmarkPlugin", package: "benchmark"),
      ]),
  ]
)
