# Rattle INT8 kernel lab

Iteration 1 experiments with signed, row-major matrix-vector products. The Rattle kernel uses the Rust dialect. Four accumulation widths compete per shape. A separate i64 reference checks every output. Trials 0–1 warm up, 2–7 select a width by median time, and 8–11 evaluate it. These are exploratory observations on synthetic data. Selection measures a parameterized loop, not four specialized binaries.

The seed directory freezes the initial experiment. Development takes place in lab. Run bash seed/check.sh for the Rust compatibility check only. The native runner needs the pinned compiler on the Linux worker. The --unproved flag means no formal verification. A speed comparison requires both binaries on the same machine. The controller stores run evidence under results locally.
