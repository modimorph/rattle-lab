#!/bin/bash
# Usage: bash select.sh training.csv [native|rust]
# Output: m,k,method,twice_median_ns
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 - "${1:?provide phase-zero CSV}" "$here/select.rt" "$tmp/main.rt" <<'PY'
import csv
from pathlib import Path
import sys

source, template, output = map(Path, sys.argv[1:])
shapes = [(1024,4096), (1027,4097), (4096,4096)]
seen = set()
rows = []
with source.open() as stream:
    for line, fields in enumerate(csv.reader(stream), 1):
        m,k,phase,t,pos,method,ns = map(int, fields)
        shape = shapes.index((m,k))
        expected = (t + (pos if (t//5)%2 == 0 else 4-pos))%5
        key = (shape,method,t)
        if (phase != 0 or not 0 <= t < 20 or not 0 <= pos < 5
                or method != expected or not 0 < ns <= 10**12 or key in seen):
            raise ValueError(f"invalid or duplicate training record at line {line}")
        seen.add(key)
        rows.append(f"[{shape},{method},{t},{ns}]")
if len(rows) != 300:
    raise ValueError("need exactly 300 phase-zero records")
marker = "/*TRAIN*/ [[0; 4]; 300]"
text = template.read_text()
if text.count(marker) != 1:
    raise ValueError("missing training placeholder")
output.write_text(text.replace(marker, "[\n"+",\n".join(rows)+"\n]"))
PY
case "${2:-native}" in
    native) bash "$here/../seed/native.sh" "$tmp" ;;
    rust)
        tail -n +2 "$tmp/main.rt" > "$tmp/main.rs"
        rustc --edition 2021 -O "$tmp/main.rs" -o "$tmp/selector"
        "$tmp/selector" ;;
    *) echo 'expected native or rust' >&2; exit 2 ;;
esac
