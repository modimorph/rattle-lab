Run from astra on a 64-bit machine. The smoke build strips only the dialect line.

    bash smoke.sh >mac-rust.csv && python3 report.py mac-rust.csv

On the configured Linux compiler host, run the same source through the shared native launcher.

    bash ../seed/native.sh "$PWD" >native.csv && python3 report.py native.csv

Records contain rows, columns, trial, method (0 row loop, 1 four-row tile), nanoseconds. Both methods may be auto-vectorized. Each call gets identical inputs within its pair and poisoned output, checked against i64 outside timing. Trials 0–3 warm up and 4–11 are reserved for exploration. The fixed candidate uses no tuning. Trials 12–35 hold out vectors on the same matrix with alternating order. Ratios above one favor tiling. Short single calls on a shared host measure local variability. The mac-rust files cover only rustc 1.98.1 on arm64 macOS.
