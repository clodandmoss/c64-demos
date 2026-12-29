#!/bin/bash
# (Paths outside this folder: the Exomizer binary and the Ultimate 64 recording tool u64.py.)
# full.sh NAME: the whole demo, U64 recording with 24 pictures, all frame starts of all parts in VICE at the same time
set -e -o pipefail; cd "$(dirname "$0")"; B=../build; PRG=$PWD/$B/badline.prg; n=$1
export EXO=${EXOMIZER:-exomizer} PARTS="steal_frame ice ice_frame out out_frame"; ./mk.sh | tail -2; ./unpcheck.sh
F=$(for p in city steal ice out; do awk '$1=="frame" {gsub(/\$/,"",$3); print $3}' $B/$p.lbl; done)
(ROWS=20 ./vice.sh $B/badline.prg 118 $B/v-$n.png $F) & cd "${U64TOOLS:?set U64TOOLS to the folder with u64.py}"
timeout 140 python3 u64.py run $PRG 112 $n | cut -c1-250; wait
ffmpeg -v error -y -ss 3 -i out/$n.mkv -vf "fps=24/109,scale=384:-1:flags=neighbor,tile=6x4" -frames:v 1 out/$n-big.png
