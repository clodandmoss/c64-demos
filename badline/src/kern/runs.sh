#!/bin/bash
# (Uses the Ultimate 64. Mean brightness of the last seconds tells whether the demo still runs.)
# runs.sh PART SECONDS TIMES TAG: start the test build again and again on the U64, brightness at the end tells if it runs
cd "$(dirname "$0")"; PRG=$PWD/../build/badline.prg; export EXO=${EXOMIZER:-exomizer}; AT=$1 ./mk.sh | tail -1; cd "${U64TOOLS:?set U64TOOLS to the folder with u64.py}"
for i in $(seq 1 $3); do timeout 60 python3 u64.py run $PRG $2 $4-$i >/dev/null
ffmpeg -v error -i out/$4-$i.mkv -vf fps=1,scale=96:68:flags=area -f rawvideo -pix_fmt gray - | python3 -c "
import sys,numpy as np
a=np.frombuffer(sys.stdin.buffer.read(),'u1').reshape(-1,68*96).mean(1).round().astype(int).tolist(); print('run $i', 'runs' if min(a[-2:])>2 else 'BLACK', a)"; done
