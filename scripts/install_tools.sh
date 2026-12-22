#!/usr/bin/env bash
# Install the week 1-3 toolchain on Ubuntu 24.04 (WSL2). Safe to re-run: if the
# laptop shuts down mid-build, run it again and it continues.
set -euo pipefail
cd "$(dirname "$0")/.."

case "$PWD" in
  /mnt/*) echo "Repo is on the Windows drive ($PWD). Move it under ~ first."; exit 1;;
esac

MIN_VERILATOR=5.036   # required by cocotb 2.x; Ubuntu's apt package is older

echo "== apt packages"
sudo apt-get update
sudo apt-get install -y \
  git gh make g++ autoconf flex bison ccache help2man perl \
  python3 python3-dev python3-venv \
  libfl2 libfl-dev zlib1g-dev liblz4-dev \
  iverilog gtkwave \
  gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf

have=$(verilator --version 2>/dev/null | awk '{print $2}' || true)
if [ -n "$have" ] && [ "$(printf '%s\n' "$MIN_VERILATOR" "$have" | sort -V | head -1)" = "$MIN_VERILATOR" ]; then
  echo "== Verilator $have already installed"
else
  echo "== building Verilator from source (the slow step)"
  mkdir -p "$HOME/src"
  [ -d "$HOME/src/verilator/.git" ] || git clone https://github.com/verilator/verilator "$HOME/src/verilator"
  (
    cd "$HOME/src/verilator"
    unset VERILATOR_ROOT
    git checkout stable
    autoconf
    ./configure
    make -j"${JOBS:-4}"     # 4 jobs keeps heat and memory down; JOBS=8 is faster
    sudo make install
  )
fi

echo "== Python venv"
[ -x .venv/bin/pip ] || python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

echo
echo "Done. Next:  source .venv/bin/activate && make check"
