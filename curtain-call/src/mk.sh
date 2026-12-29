#!/bin/bash
# mk.sh: build/curtain-call.prg
set -e; cd "$(dirname "$0")"; mkdir -p build rec
# city, cast and score generate build/, then 64tass
python3 city.py; python3 cast.py; python3 score.py | head -1
64tass -q -C -Wno-portable -o build/curtain-call.prg -L build/main.lst -l build/main.sym main.asm
grep -E '^end' build/main.sym; ls -l build/curtain-call.prg | awk '{print $5,$9}'
