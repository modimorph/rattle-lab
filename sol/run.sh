#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
cxx="${CXX:-c++}"
build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT
flags=(-std=c++17 -O3 -Wall -Wextra -Wpedantic)
compiler="$("$cxx" --version)"
case "$compiler" in
    *clang*) scalar=(-fno-vectorize -fno-slp-vectorize) ;;
    *) scalar=(-fno-tree-vectorize) ;;
esac

"$cxx" "${flags[@]}" "${scalar[@]}" -DGEMV_NAME=gemv_scalar -c loop.cpp -o "$build/scalar.o"
"$cxx" "${flags[@]}" -c loop.cpp -o "$build/auto.o"
"$cxx" "${flags[@]}" benchmark.cpp avx2.cpp "$build/scalar.o" "$build/auto.o" -o "$build/gemv"
"$build/gemv" "$@"
