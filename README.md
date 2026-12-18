# Rattle INT8 inference lab

This experiment measures signed INT8 matrix-vector products with INT32 outputs against INT64 reference calculations. The PC handles all compilation and benchmarks. The Mac coordinates the experiments. Every runtime has separate evidence.

## First PC measurements

The RTX 4090 pilot uses PyTorch 2.8.0+cu128 and Triton 3.4.0. Training selects one of four Triton configurations using twenty batches per candidate. Three new matrices contribute twelve held-out pairs each. A batch measures twenty calls using CUDA events, with inputs resident on the GPU. Results include possible gaps between launches. The eager baseline casts, multiplies and reduces the data in separate operations. It is not an optimized vendor GEMV.

| Shape | PyTorch eager median µs | Triton median µs | Median paired ratio | Wins |
|---|---:|---:|---:|---:|
| 1024 × 4096 | 39.14 | 15.28 | 2.538× | 36/36 |
| 1027 × 4097 | 36.50 | 15.08 | 2.396× | 36/36 |
| 4096 × 4096 | 181.43 | 15.13 | 12.056× | 36/36 |

**Repeatability matters.** The first repeat at 1024 × 4096 used a different seed. It selected configuration 3 instead of 1 and measured 51.58 µs eager and 34.51 µs Triton, with a paired ratio of 1.613× and 35/36 wins. The cause of the variation is unresolved. The pilot alone cannot predict deployment latency.

[516 initial measurements](evidence/gpu-pc.csv) · [344 repeat measurements](evidence/gpu-00.csv) · [Independent verifier](sol/verify_gpu.py)

## Rattle and CPU experiment

- The [Rattle tuner](lab/main.rt) tries multiple accumulation widths and row tiles. The [frozen seed](seed/main.rt) provides a simpler comparison. The [GPU selector](gpu/select.rt) replays training data only. The measured GPU kernels are Triton. The first three GPU selections were reproduced with the selector compiled by Rust.
- On the i9-14900K under WSL2, the Rust compatibility build of [split-row search](astra/search/main.rt) selected eight rows on two shapes. It beat four-row tiling in 54/54 and 51/54 pairs with median ratios 1.0594× and 1.0555×. See [628 rows](evidence/search-pc.csv).
- The [C++ comparator](sol/README.md) recorded 324 samples including AVX2. The processor was also building the compiler, so these are exploratory results.
- Native Rattle measurements require the Rattle executable. Neither Rust compatibility tests nor Triton times count as native Rattle. The compiler command uses --unproved. A successful run provides no formal proof.

## Reproduction

Use the Linux PC with an isolated working directory. The project-specific SSH wrappers assume the configured PC alias and paths. For direct runs use the commands below. The sweep and bootstrap scripts are specific to the development machines.

```sh
python3 sol/verify_gpu.py evidence/gpu-pc.csv
python3 astra/search/report.py evidence/search-pc.csv
bash sol/run.sh > cpp.csv
python3 gpu/bench.py > fresh-gpu.csv
python3 sol/verify_gpu.py fresh-gpu.csv
awk -F, '$3==0' fresh-gpu.csv > training.csv
bash gpu/select.sh training.csv native
```
