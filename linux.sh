#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export COPYFILE_DISABLE=1
remote='wsl.exe -d Ubuntu-24.04 --cd ~ -- bash -s'
ssh pc "$remote" <<'END'
mkdir -p ~/rattle-lab-v1/paired
END
tar -cf - seed/{main.rt,smoke.sh,native.sh} astra/{main.rt,smoke.sh} sol/{benchmark.cpp,avx2.cpp,gemv.h,loop.cpp,run.sh} | ssh pc 'wsl.exe -d Ubuntu-24.04 --cd ~ -- tar -xf - -C rattle-lab-v1/paired'
ssh pc "$remote" <<'END'
set -eu
export PATH="$HOME/.cargo/bin:$PATH"
cd ~/rattle-lab-v1/paired
rustc -V
g++ --version | head -1
for name in seed astra sol; do
 file=smoke
 if [ "$name" = sol ]; then file=run; fi
 taskset -c 2 bash "$name/$file.sh" >"$name.csv"
done
END
for name in seed astra sol; do
 ssh pc "wsl.exe -d Ubuntu-24.04 --cd ~ -- cat rattle-lab-v1/paired/$name.csv" | tr -d '\r' >"evidence/$name-wsl.csv"
done
python3 astra/report.py evidence/astra-wsl.csv
python3 seed/select.py evidence/seed-wsl.csv
