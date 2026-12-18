# Split-row GEMV search

On the configured 64-bit Linux PC from astra/search

    bash ../../seed/native.sh "$PWD" >native.csv && python3 report.py native.csv
    bash smoke.sh >rust.csv && python3 report.py rust.csv

The smoke script removes only the dialect declaration. Each build trains independently. Record compiler version, host, load and source hash with each run. Use separate CSVs when repeating. The included mac-rust.csv is an earlier Rust-only smoke run.

Each record contains rows, columns, phase, trial, order position, method and elapsed nanoseconds. Methods 0 and 1 are the original row loop and four-row tile. Methods 2–4 pre-slice 2, 4 or 8 rows before the column loop to allow bounds checks to move outside the reduction. Compilers may auto-vectorize any method.

Per shape, phase 0 drops five warmup rounds and uses 20 training rounds. The fastest median among methods 2–4 wins, breaking ties toward smaller tiles. Both reference methods always remain in the comparison. Three unseen matrices each use three warmup and 18 measured rounds with fresh vectors. Rotations and reversed rotations balance position and within-round precedence. Every call starts with poisoned output and is checked against an independent i64 reduction outside timing. Edge tests cover row remainders and maximum supported accumulation. The report verifies the full order and frozen choice before summarizing each shape.

Ratios above one favor the selected candidate. These shared-host, hot-data measurements include dispatch and timer overhead. The three matrices share one process. Paired rounds are descriptive and do not establish independent replication across hosts or compiler builds.
