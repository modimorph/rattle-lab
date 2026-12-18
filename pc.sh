#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mode=${1:?}
case "$mode" in
  search) files=(astra/search/main.rt astra/search/smoke.sh) ;;
  gpu) files=(gpu/bench.py) ;;
  *) exit 2;;
esac
dest=rattle-lab-v1/comparisons
ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- mkdir -p $dest"
COPYFILE_DISABLE=1 tar --no-xattrs -cf - "${files[@]}" | ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- tar -xf - -C $dest"
ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- bash -s -- $mode" <<'REMOTE' >"evidence/$mode-pc.csv.tmp"
set -eu
cd ~/rattle-lab-v1/comparisons
export PATH="$HOME/.cargo/bin:$PATH"
case "$1" in
 search) taskset -c 2 bash astra/search/smoke.sh ;;
 gpu) nvidia-smi --query-gpu=name,memory.free,utilization.gpu,temperature.gpu --format=csv >&2
 export TRITON_CACHE_DIR=$PWD/.cache
 python3 gpu/bench.py ;;
esac
REMOTE
tr -d '\r' <"evidence/$mode-pc.csv.tmp" >"evidence/$mode-pc.csv"
rm "evidence/$mode-pc.csv.tmp"
