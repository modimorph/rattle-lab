#!/bin/bash
set -eu
cd "$(dirname "$0")"
ssh -o BatchMode=yes pc 'wsl.exe -d Ubuntu-24.04 -- bash -s' >results/bootstrap.log 2>&1 <<'REMOTE'
set -euo pipefail
export PATH="$HOME/.cargo/bin:$PATH"
mkdir -p ~/rattle-lab-v1
cd ~/rattle-lab-v1
exec 9>bootstrap.lock
flock -n 9
rev=3237c1496bb7566637d2bacf51c67d8c984d4e56
if ! test -d upstream/.git; then git clone --depth 1 https://github.com/anthropics/rattle.git upstream; fi
cd upstream
test "$(git rev-parse HEAD)" = "$rev" || { git fetch --depth 1 origin "$rev"; git checkout --detach "$rev"; }
cd rattle
rustup target add --toolchain nightly-2026-08-15 x86_64-unknown-linux-musl
nice -n 10 timeout 6h bash bootstrap.sh
cmp build/stage4/rattle build/stage5/rattle
sha256sum build/rattle
REMOTE
tail -1 results/bootstrap.log > results/compiler.sha256
