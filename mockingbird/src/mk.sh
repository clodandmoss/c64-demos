#!/bin/bash
# mk.sh: build/mock.prg from the learned sounds
set -e; cd "$(dirname "$0")"; mkdir -p build rec; python3 art.py; python3 scene.py; python3 song.py
# sprites (art.py), scene (scene.py), tune (song.py), then 64tass
64tass -q -C -Wno-portable -o build/mock.prg -L build/main.lst -l build/main.sym main.asm 2>&1 | head -8; ls -l build/mock.prg | awk '{print $5,$9}'
