#!/bin/bash
# (Test build with AT=<part>: the demo starts one bar before that part.)
# t.sh PART SECONDS NAME: test build from that part on, U64 recording and sheet of 6 pictures, frame start in VICE
set -e -o pipefail; cd "$(dirname "$0")"; B=../build; PRG=$PWD/$B/badline.prg; n=$3; P=(x city steal ice out)
export EXO=${EXOMIZER:-exomizer}; AT=$1 ./mk.sh | tail -3; F=$(awk '$1=="frame" {gsub(/\$/,"",$3); print $3}' $B/${P[$1]}.lbl)
(./vice.sh $B/badline.prg $(( $2 + 5 )) $B/v-$n.png $F) & U=${U64TOOLS:?folder\ with\ u64.py}
(cd $U; timeout $(($2+30)) python3 u64.py run $PRG $(($2+2)) $n >/dev/null; ffmpeg -v error -y -ss ${SS:-4.2} -i out/$n.mkv -vf "fps=${N:-6}/($2-2.2),scale=384:-1:flags=neighbor,tile=${T:-3x2}" -frames:v 1 out/$n-big.png) & wait
