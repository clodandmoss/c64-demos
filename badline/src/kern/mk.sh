#!/bin/bash
# BUILD: music (only when music.py changed), tables, pictures, frame code, then link.py.
# $PARTS = extra generator scripts for parts 2-4 (full.sh sets "steal_frame ice ice_frame out out_frame").
# mk.sh [START]: music, pictures, frame code, all parts, one program. EXO=path packs it
set -e -o pipefail; cd "$(dirname "$0")"; B=../build; A="64tass -q -a -C -Wno-portable"
mkdir -p $B; [ -z "$CHARROM" ] || cp "$CHARROM" $B/chargen  # CHARROM=path of the C64 character ROM
# pack.c is compiled once. Music and table scripts run in the background, then the picture and frame
# generators in parallel, then the link. EXO=... crunches the result into badline.prg.
[ $B/pack -nt pack.c ] || gcc -O3 -w -o $B/pack pack.c
{ [ $B/pages.bin -nt ../music/music.py ] || (cd ../music; python3 music.py $B | tail -1); (cd ../music; python3 tables.py $B/tables.inc); } & a=$!
for p in title city city_frame $PARTS; do python3 $p.py $B & j="$j $!"; done
for i in $a $j; do wait $i; done
python3 link.py $B | tee $B/link.txt
[ -z "$EXO" ] || { "$EXO" sfx sys -q -x 'inc $d020' -o $B/badline.prg $B/all.prg; command ls -l --color=never $B/badline.prg | awk '{print "packed",$5,"bytes,",int(($5+253)/254),"blocks"}'; }
