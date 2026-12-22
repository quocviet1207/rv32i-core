#!/usr/bin/env bash
# Verify each tool exists, is new enough, and that rv32i code really compiles.
fail=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fail=1; }

for t in git make g++ iverilog gtkwave; do
  if command -v "$t" >/dev/null; then ok "$t"; else bad "$t not found"; fi
done

v=$(verilator --version 2>/dev/null | awk '{print $2}')
if [ -z "$v" ]; then bad "verilator not found"
elif [ "$(printf '%s\n' 5.036 "$v" | sort -V | head -1)" = 5.036 ]; then ok "verilator $v"
else bad "verilator $v is older than 5.036"; fi

if command -v cocotb-config >/dev/null; then ok "cocotb $(cocotb-config --version)"
else bad "cocotb not found (did you run: source .venv/bin/activate ?)"; fi

P=riscv64-unknown-elf-
if command -v ${P}gcc >/dev/null; then
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  printf 'int f(int a, int b) { return a + b; }\n' > "$tmp/t.c"
  if ${P}gcc -march=rv32i -mabi=ilp32 -O1 -ffreestanding -c "$tmp/t.c" -o "$tmp/t.o"; then
    ok "${P}gcc builds rv32i:"
    ${P}objdump -d "$tmp/t.o" | sed -n '/<f>:/,$p' | sed 's/^/          /'
  else bad "${P}gcc cannot build rv32i"; fi
else bad "${P}gcc not found"; fi

[ $fail = 0 ] && echo "All tools OK." || echo "Fix the FAIL lines above."
exit $fail
