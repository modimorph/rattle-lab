# Local Rattle inference experiment · 2026-12-18

## Bounded rectangular projections · 2026-12-18

The kernel, adversarial preflight and tuner were already present. Added seven projections after the original six shapes in main.rt. The new m×k sequence is 256×768, 3072×768, 768×3072, 4096×1024, 1025×4099, 11008×4096 and 4096×11008. It includes expansion and contraction, an odd row count with a three-element 8-lane tail, and weight sizes from 192 KiB to 43 MiB. Cache residency was not measured.

Before allocating, require positive m and k, k ≤ 65536 and m ≤ floor((50331648 − k)/(k + 8)). One live matrix, input, i32 oracle and i32 output request m×k + k + 8m bytes, at most 45,180,928 for these cases. The 48 MiB limit covers vector payload only. Training weights leave scope before holdout allocation. New weights use the high byte after each xorshift32 step (13, 17, 5), initialized to 13 for warmup/training and 29 for holdout. This avoids the legacy fixture's 2176-byte repetition in aligned rows. Inputs still use the periodic generator. Equal-sized matrices reuse streams across shapes.

### Local evidence

Darwin arm64, rustc 1.98.1 (48a229cea 2026-09-01), edition 2021, dialect line removed. No rattle on PATH. The inspected ../results/bootstrap.log ended at antt-cli compilation. No Linux Rattle result for this revision. Seed and operational files unchanged.

- Debug and optimized Rust passed 9/9 tests each. Tested the budget boundary for every k from 1 through 65536 against u128 arithmetic, invalid sizes including wrapping dimensions, both weight seeds, 34 distinct 4096-byte rows per seed, and guarded nine-row outputs against a separate i64 dot product at all six projection widths.
- Optimized Rust exited 0 after preflight and 208 warmup, 416 training and 208 holdout calls with oracle checks. Saved evidence/darwin-rust-projections.csv and .picks. replay.rs verified 624 ordered timings and 13 selections (2, 8, then eleven 1s). The first 288 keys matched ../results/mac-rust.csv via cmp. Archived tuner evidence passed with --legacy. Legacy select.py only handles the old six shapes and uses different scoring.
- Final run child ru_maxrss was 58,572,800 bytes via Python resource.getrusage on Darwin. No zero durations in the saved run. An earlier run had 13 zero readings at 17×1 and picks varied across runs. No timing conclusion.
- Replay exited 101 for a six-shape prefix in full mode, a full run in legacy mode and changing the first projection's m from 256 to 257. A disposable optimized copy incremented the last output at 1025×4099, trial 8, lane 8. It exited 101 at row 1024 (453265 vs 453266) after 480 CSV rows. The failed shape emitted only its pick. Replaced full-vector mismatch dumps with first-row diagnostics and repeated the fault check.
- Local harness issues resolved during testing. macOS time -l exited 1 on denied kern.clockrate after the program emitted all rows. Reran directly. Python imported local select.py instead of stdlib select, so used python3 -I. zsh rejected assignment to read-only status, retried with rc. SDK lookup warned about file events and cache access, builds succeeded.

## Native tuner · 2026-12-18

main.rt now runs four untimed warmup rounds (IDs 12–15), eight training rounds (0–7) and four held-out rounds (8–11) per shape. All four lanes share each round's data and occupy each position once per four rounds. Inputs use fixture seeds 5 + ID. Warmup and training use weight seed 13. The immutable pick goes to stderr before generating holdout weights with seed 29. These are disjoint deterministic fixtures from the same generator, not independent workload samples.

Selection minimizes the sum of the middle two sorted within-round differences in nanoseconds from lane 1 over training only. Ties favor fewer lanes. Each call gets fresh sentinel output and an i64 oracle comparison outside the timer. CSV output is buffered until the shape passes. The five columns and order are unchanged, but fixtures and trial roles changed. Legacy select.py uses trials 2–7 and marginal medians. Use replay.rs for this revision.

Darwin arm64, rustc 1.98.1, edition 2021, dialect line removed. Debug and optimized tests passed 7/7 each, including rotation balance, distinct inputs at all six widths, ties, an outlier and a case where paired and marginal rankings differ. SDK lookup warned about file events and the cache directory. Builds succeeded.

- Optimized run passed the adversarial preflight and 96 warmup + 192 training + 96 holdout calls. CSV keys matched ../results/mac-rust.csv via cmp. Saved evidence/darwin-rust-tuner.csv and evidence/darwin-rust-tuner.picks. Independent Rust replay verified all 288 ordered rows and picks 4, 8, 1, 1, 1, 1 in ascending k order. At m=17 k=1, trial 5 lane 4 and trial 9 lane 8 read 0 ns. No performance conclusion.
- Replacing all 96 holdout times in a copy with 0 ns for lane 2 and 10000000 ns otherwise preserved all replay selections. Changing the first recorded pick from 4 to 8 failed replay with exit 101.
- Disposable optimized Rust copy incremented y[0] after trial 8 lane 1. It emitted pick,17,1,2 before failing at m=17 k=1, expected -1519 vs -1518, exit 101, zero CSV rows. The different first pick across builds reinforces the need for noise checks.
- No local rattle on PATH. Inspected ../results/bootstrap.log still ended at antt-cli compilation. No Linux Rattle execution evidence for this revision. Seed and operational files unchanged.

## Fixed-width INT8 GEMV

Implemented in main.rt under the Rust dialect. The dispatcher checks the shape once and selects 1, 2, 4 or 8 explicit i32 accumulators. Wider kernels reduce after a scalar remainder loop. The existing 1..=65536 column bound limits the absolute sum to 65536 × 16384 = 1073741824. Shape validation uses remainder and division to avoid overflowing rows × columns. Zero rows remain valid. Call through gemv, since the specialized functions assume validated inputs.

## Adversarial preflight · 2026-12-18

main.rt checks 358 deterministic cases before starting any timers. Each case uses the scalar i64 oracle and fresh sentinel outputs for 1, 2, 4 and 8 accumulators. This gives 1,432 kernel calls and 5,572 row comparisons.

| Diagnostic family | Cases | Coverage |
| --- | ---: | --- |
| 0 | 24 | Original three-row fixtures, k=1..24 |
| 1 | 33 | k=1..24 and 65528..65536, x=-128, five rows covering both product limits, cancellation, zero and stride-17 sparsity including the last column |
| 2 | 300 | Every single impulse position at k=1..24, alternating -128 and 127 by position, three dense weight rows |
| 3 | 1 | 256 cyclic weight rows against a byte ramp, all 65,536 ordered signed byte pairs once across the matrix |

Pair coverage is aggregate. It does not isolate each product or exercise every pair in every lane.

- Darwin arm64, rustc 1.98.1, replay below passed 5/5 tests in debug and 5/5 with -O. Separate Rust tests checked pair uniqueness and coverage, and checked all five extreme row sums independently. SDK discovery again warned about file events and the cache directory. Builds succeeded.
- Optimized main completed all 288 timed calls with matching outputs. CSV columns 1–4 matched ../results/mac-rust.csv in order via cmp. select.py produced six records. No timing conclusions.
- Negative control in a disposable optimized Rust test copy skipped the gemv8 a7 product only for input 7 and weight 42. tail_sweep exited 101 at family=3 case=0 k=256 lanes=8 row=35. Expected 408064, observed 407770, difference 294. The earlier families passed before this failure.
- No local rattle on PATH. Latest inspected ../results/bootstrap.log ended with antt-cli compiling. No Linux Rattle output for these changes. Seed and operational files untouched.

## Earlier kernel evidence

Darwin arm64, rustc 1.98.1 (48a229cea 2026-09-01), edition 2021. Only the dialect line was removed for Rust. No Linux Rattle execution or performance result for this revision.

- Debug and -O each passed 3/3 tests in kernel_tests.rs. The native preflight compares 24 widths × 4 variants × 3 rows to an i64 oracle. Rust also checked widths 65528..=65536 with extreme and alternating signs, output sentinels, 20 invalid shape calls, seven invalid lane counts, empty output and a synthetic wrapping shape.
- Optimized main passed all 288 timed-call output comparisons. The first four CSV fields matched ../results/mac-rust.csv byte-for-byte in order. Unchanged select.py accepted the new CSV and emitted six records. No timing inference.
- Negative control in a disposable Rust copy changed only gemv8's tail to skip the last term. Optimized tail_sweep failed as expected at k=1, exit 101, expected [-195, 24, 243], got [0, 0, 0].
- Local xcrun reported file event and cache warnings during SDK lookup. Compilation succeeded. The first test command was rejected for recursive forced cleanup before execution. Reran with an isolated lab directory and removed named artifacts individually.
- ../results/first-attempt.log recorded E0463 for missing std on x86_64-unknown-linux-musl. The later bootstrap.log snapshot showed antt-tactics compiling. No local rattle executable on PATH. Seed and operational files unchanged.

## Replay from lab/ with an installed rustc

```sh
set -eu
d=$(mktemp -d "$PWD/check.XXXXXXXX")
export TMPDIR="$d" RUSTUP_AUTO_INSTALL=0
tail -n +2 main.rt > "$d/main.rs"
cat "$d/main.rs" kernel_tests.rs > "$d/check.rs"
rustc --edition 2021 --test "$d/check.rs" -o "$d/debug"
"$d/debug"
rustc --edition 2021 --test -O "$d/check.rs" -o "$d/opt"
"$d/opt"
rustc --edition 2021 -O "$d/main.rs" -o "$d/test"
"$d/test" > "$d/out.csv" 2> "$d/picks"
rustc --edition 2021 -O replay.rs -o "$d/replay"
"$d/replay" "$d/out.csv" "$d/picks"
"$d/replay" evidence/darwin-rust-tuner.csv evidence/darwin-rust-tuner.picks --legacy
"$d/replay" evidence/darwin-rust-projections.csv evidence/darwin-rust-projections.picks
head -n 288 "$d/out.csv" | cut -d, -f1-4 > "$d/keys"
cut -d, -f1-4 ../results/mac-rust.csv | cmp - "$d/keys"
```

## Next priorities

1. Add native row tiling candidates, including incomplete tiles. Check odd shapes and memory bounds against the oracle. Extend replay to track tile and lane choices.
2. Check native dialect compatibility when Linux output becomes available, especially i128, sorting and stderr. Keep seed evidence separate.
3. Address zero-duration samples with checked batching and optimizer controls before interpreting timings. Audit fixture correlations and holdout isolation.
