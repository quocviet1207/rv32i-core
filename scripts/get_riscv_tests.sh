#!/usr/bin/env bash
# Downloads the official RISC-V tests into tb/riscv_tests/src (not saved in this repo).
# Always the same version, so a result can be repeated.
set -euo pipefail

URL=https://github.com/riscv-software-src/riscv-tests.git
VERSION=7cd98fb4c6c96ef2b9c98f232a3538d444eb089e
DIR="$(cd "$(dirname "$0")/.." && pwd)/tb/riscv_tests/src"

if [ "$(git -C "$DIR" rev-parse --show-toplevel 2>/dev/null)" = "$DIR" ] &&
   [ "$(git -C "$DIR" rev-parse HEAD 2>/dev/null)" = "$VERSION" ]; then
  exit 0
fi

echo "Downloading riscv-tests ${VERSION:0:7}"
mkdir -p "$DIR"
git -C "$DIR" init -q
git -C "$DIR" fetch -q --depth 1 "$URL" "$VERSION"
git -C "$DIR" -c advice.detachedHead=false checkout -q FETCH_HEAD
