#!/bin/bash
set -eu
app=$(realpath "$1")
cd "$HOME/rattle-lab-v1/upstream/rattle"
source bootstrap/steps.sh
args=()
for c in library/{core,os,access,heap,global,alloc,std}; do
    entry="$(name "$c")=$(root "$c")"
    for dep in $(dependencies "$c"); do entry+=",$(name "$dep")"; done
    args+=("$entry")
done
build/rattle build --unproved -O3 --crate-name bench --library-crates core,os,access,heap,global,alloc,std --output "$app/bench" "${args[@]}" "bench=$app/main.rt,core,std" >&2
"$app/bench"
