#!/bin/bash
set -eu
cd "$(dirname "$0")"
for i in {1..360}; do
 if test -s results/compiler.sha256; then break; fi
 sleep 60
done
test -s results/compiler.sha256
ssh pc 'wsl.exe -d Ubuntu-24.04 --cd ~ -- bash -s' >results/wsl.log 2>&1 <<'REMOTE'
set -eu
cd ~/rattle-lab-v1
mkdir -p seed
REMOTE
tar -C seed -cf - main.rt native.sh smoke.sh | ssh pc 'wsl.exe -d Ubuntu-24.04 --cd ~ -- tar -C rattle-lab-v1/seed -xf -'
ssh pc 'wsl.exe -d Ubuntu-24.04 --cd ~ -- bash -s' >>results/wsl.log 2>&1 <<'REMOTE'
set -eu
export PATH="$HOME/.cargo/bin:$PATH"
cd ~/rattle-lab-v1/seed
bash smoke.sh >rust.csv
bash native.sh "$PWD" >rattle.csv
REMOTE
for lang in rust rattle; do
 ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- cat rattle-lab-v1/seed/$lang.csv" | tr -d '\r' >results/linux-$lang.csv
 python3 seed/select.py results/linux-$lang.csv >results/linux-$lang.jsonl
done
