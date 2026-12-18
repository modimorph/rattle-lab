#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tail -n +2 main.rt > "$tmp/main.rs"
rustc --edition 2021 -O "$tmp/main.rs" -o "$tmp/bench"
"$tmp/bench"
