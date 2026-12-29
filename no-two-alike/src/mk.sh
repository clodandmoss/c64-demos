#!/bin/bash
# mk.sh [output]: build/no-two-alike.prg
set -e; cd "$(dirname "$0")"; mkdir -p build rec
# 1. village (scene.py), music (score.py), tables (tabs.py) into build/
python3 scene.py; python3 score.py; python3 tabs.py
# 2. assemble: -C case sensitive, -L listing, -l label file (sim.py reads it)
64tass -q -a -C -Wno-portable -o ${1:-build/no-two-alike.prg} -L build/main.lst -l build/main.sym main.asm
# 3. show where the big blocks ended
grep -E '^(end_|boot|main)\b' build/main.sym; ls -l ${1:-build/no-two-alike.prg} | cut -c20-90
