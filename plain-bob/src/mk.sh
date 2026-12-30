#!/bin/bash
# Build: graphics and tables, assemble to build/raw.prg, pack with exomizer to
# build/plain-bob.prg (starts at 2064), and a debug build.

# mk.sh: build/raw.prg (unpacked) and build/plain-bob.prg (packed)
set -e; cd "$(dirname "$0")"; mkdir -p build; python3 ropes.py >/dev/null; python3 assets.py >/dev/null; python3 score.py; python3 texts.py; python3 tabs.py; python3 solid.py
# the generators, then 64tass (-a = ASCII source, -C = case sensitive)
64tass -q -a -C -Wno-portable -o build/raw.prg -L build/main.lst -l build/main.sym main.asm
grep -E '^(code[1234]b?|start|data[23])\b' build/main.sym | tr '\n' ' '; echo
${EXOMIZER:-exomizer} sfx 2064 -q -n -o build/plain-bob.prg build/raw.prg; command ls -l --color=never build/raw.prg build/plain-bob.prg | cut -c20-
64tass -q -a -C -Wno-portable -DDEBUG=1 -o build/debug.prg main.asm
