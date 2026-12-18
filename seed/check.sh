#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
bash seed/smoke.sh >results/mac-rust.csv
python3 seed/select.py results/mac-rust.csv >results/mac-rust.jsonl
