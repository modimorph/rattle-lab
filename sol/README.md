# Signed INT8 GEMV comparator

This standalone C++17 benchmark computes row-major signed-byte matrix–vector products with signed i32 outputs. It covers the six original Rattle shapes with the exact seed fixture and input mutations, then adds three batch-one projection shapes. The projection inputs are synthetic and include a 4097-column tail.

```sh
./run.sh --check-only
./run.sh > raw.csv
python3 summary.py raw.csv > summary.jsonl
```

Use `CXX` to select Clang or GCC. The runner compiles the same i32 loop with vectorization disabled and with the compiler’s normal `-O3` vectorization. On x86, it also dispatches to an explicit signed-widening AVX2 kernel when the host reports AVX2. All paths check every output against a separate i64 oracle. The correctness run includes SIMD boundaries, single-column impulses, all 65,536 signed byte pairs, cancellation, zero and sparse rows, and maximum supported width. No runtime or model dependency is required.

Each shape gets two warmup trials and twelve measured trials. Every candidate receives the same input and call count in a trial, and each candidate occupies every timing position equally often. CSV records batch nanoseconds and call count. The summary reports per-call medians and the median and median absolute deviation of same-trial ratios. The timings measure repeatedly applied GEMV with preallocated inputs and outputs. They exclude fixture generation, the oracle and correctness checks.

## Local measurement

Apple M2 Pro, arm64, Apple Clang 21.0.0. Compiler optimization diagnostics and assembly confirmed vectorization of the optimized loop and signed dot-product instructions. Median per-call timings are in microseconds.

| Rows × columns | Scalar i32 | Compiler-vectorized i32 | Paired median speedup | Speedup MAD |
| --- | ---: | ---: | ---: | ---: |
| 1024 × 4097 | 1,430 | 89.29 | 16.08× | 0.18× |
| 4096 × 4096 | 5,635 | 358.21 | 15.90× | 0.60× |
| 11008 × 4096 | 15,175 | 1,025.81 | 15.28× | 0.84× |

Each projection shape recorded 12 of 12 wins for the compiler-vectorized kernel. The x86_64 AVX2 build linked and its disassembly contains the expected signed-extension and multiply-add instructions. Runtime AVX2 performance remains unmeasured on this arm64 host. Compare against Rattle using the same machine, inputs and call protocol.

[Raw samples](evidence/mac-arm64.csv) · [Paired summaries](evidence/mac-arm64-summary.jsonl) · [Run metadata](evidence/mac-arm64-checks.txt)

## Intel i9-14900K measurement

Ubuntu 24.04 on WSL, GCC 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.2), pinned to logical CPU 2 with `taskset`. The GCC build enables normal `-O3` auto-vectorization without a host-specific architecture flag. The explicit AVX2 function uses a separate function target and runtime dispatch. The Apple suite uses Apple Clang and arm64 dot-product instructions. The two suites also differ in hardware and host environment.

| Rows × columns | Scalar µs | Auto-vectorized µs | AVX2 µs | AVX2 vs. auto paired median | Speedup MAD |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1024 × 4097 | 850.05 | 297.33 | 94.30 | 3.19× | 0.30× |
| 4096 × 4096 | 3383.56 | 1208.87 | 515.92 | 2.38× | 0.08× |
| 11008 × 4096 | 9156.95 | 3794.29 | 2145.31 | 1.78× | 0.05× |

AVX2 beat both C++ baselines in 12 of 12 trials for each projection shape. At seed widths 1 and 7 the scalar kernel beat both optimized candidates in all twelve trials.

[Raw WSL samples](../evidence/sol-wsl.csv)
