#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
dest=rattle-lab-v1/integration
ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- mkdir -p $dest"
git archive df4b9f15ad6e02e4d89142098e81b1082efaa203 lab/main.rt lab/replay.rs seed/native.sh | ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- tar -xf - -C $dest"
COPYFILE_DISABLE=1 tar --no-xattrs -cf - astra/search/main.rt gpu/select.sh gpu/select.rt evidence/gpu-pc.csv | ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- tar -xf - -C $dest"
ssh pc 'wsl.exe -d Ubuntu-24.04 --cd ~ -- bash -s' <<'REMOTE' >evidence/selector-rust.csv
set -eu
export PATH="$HOME/.cargo/bin:$PATH"
cd ~/rattle-lab-v1/integration
awk -F, '$3==0' evidence/gpu-pc.csv >training.csv
bash gpu/select.sh training.csv rust
rustc -O --edition 2021 lab/replay.rs -o replay
REMOTE
tr -d '\r' <evidence/selector-rust.csv >results/selector.expected
printf '1024,4096,1,29952\n1027,4097,3,29840\n4096,4096,2,30002\n' | cmp - results/selector.expected
for attempt in {1..350}; do
 if grep -q '^Stage 3' results/bootstrap.log || test -s results/compiler.sha256; then break; fi
 sleep 60
done
ssh pc 'wsl.exe -d Ubuntu-24.04 --cd ~ -- bash -s' <<'REMOTE'
set -eu
cd ~/rattle-lab-v1/integration
root=~/rattle-lab-v1/upstream/rattle
for compiler in build/stage2/rattle build/stage3/rattle build/rattle; do
 test -x "$root/$compiler" || continue
 sha256sum "$root/$compiler"
 sed -i "s|^build/[^ ]* build |$compiler build |" seed/native.sh
 bash gpu/select.sh training.csv native >selected.csv && break
done
test -s selected.csv
taskset -c 2 bash seed/native.sh "$PWD/astra/search" >search.csv
taskset -c 2 bash seed/native.sh "$PWD/lab" >tuner.csv 2>tuner.err || { tail -60 tuner.err; exit 1; }
./replay tuner.csv tuner.err
REMOTE
for f in selected search tuner; do
 ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- cat $dest/$f.csv" | tr -d '\r' >"evidence/$f-native.csv"
done
cmp results/selector.expected evidence/selected-native.csv
python3 astra/search/report.py evidence/search-native.csv
