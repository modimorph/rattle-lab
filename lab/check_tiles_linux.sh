#!/bin/bash
set -euo pipefail
[[ $(uname -s) == Linux ]] || { echo "Linux PC only" >&2; exit 2; }
cd "$(dirname "$0")"
d=$(mktemp -d "$PWD/tiles.XXXXXXXX")
echo "Artifacts in $d"
export TMPDIR="$d" RUSTUP_AUTO_INSTALL=0
tail -n +2 main.rt > "$d/main.rs"
cat "$d/main.rs" kernel_tests.rs > "$d/check.rs"
for mode in debug opt; do
    flags=()
    if [[ $mode == opt ]]; then flags=(-O); fi
    rustc --edition 2021 --test "${flags[@]}" "$d/check.rs" -o "$d/$mode"
    "$d/$mode" > "$d/$mode.log"
    grep -F 'test result: ok. 10 passed; 0 failed' "$d/$mode.log"
done
rustc --edition 2021 -O replay.rs -o "$d/replay"
"$d/replay" evidence/darwin-rust-tuner.{csv,picks} --legacy > "$d/legacy.log"
"$d/replay" evidence/darwin-rust-projections.{csv,picks} --projections > "$d/projections.log"
rustc --edition 2021 -O "$d/main.rs" -o "$d/compat"
"$d/compat" > "$d/compat.csv" 2> "$d/compat.picks"
verify() {
    "$d/replay" "$d/$1.csv" "$d/$1.picks" > "$d/$1.summary"
    [[ $(wc -l < "$d/$1.summary") -eq 13 ]]
    awk -F, '$6 == 0 {z++} END {print NR, "samples,", z+0, "zero durations"; exit (NR != 1664)}' "$d/$1.csv"
}
verify compat
# Alter one product in the fourth row of the 4x2 kernel.
sed 's/a31 += w\[base + 3 \* k + i + 1\]/a31 += w[base + 2 * k + i + 1]/' "$d/check.rs" > "$d/fault.rs"
rustc --edition 2021 --test -O "$d/fault.rs" -o "$d/fault"
if "$d/fault" --exact tail_sweep > "$d/fault.log" 2>&1; then exit 1; fi
grep -F 'family=1 case=2 k=2 tile=4 lanes=2 row=3' "$d/fault.log"
awk -F, 'BEGIN {OFS=","} NR==1 {$4=2} {print}' "$d/compat.csv" > "$d/bad.csv"
if "$d/replay" "$d/bad.csv" "$d/compat.picks" > "$d/bad.log" 2>&1; then exit 1; fi
grep -F '17,1,0,2,1' "$d/bad.log"
awk -F, 'BEGIN {OFS=","} $3>=8 {$6=($4==4 ? 1 : 9999999)} {print}' "$d/compat.csv" > "$d/changed.csv"
"$d/replay" "$d/changed.csv" "$d/compat.picks" > "$d/changed.summary"
echo "Rust compatibility gates passed"
