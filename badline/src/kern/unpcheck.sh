#!/bin/bash
# Runs unp.c for every packed part found in link.txt.
# unpcheck.sh: unpack every stored part in the simulator and compare it with the assembled one
cd "$(dirname "$0")"; B=../build; gcc -O2 -w -o $B/unp unp.c; U=$(awk '$1=="unpack" {gsub(/\$/,"",$3); print $3}' $B/core.lbl)
grep -o '[a-z]* *[0-9]* bytes packed at \$[0-9a-f]*' $B/link.txt | while read p n b k t a; do echo -n "$p: "; $B/unp $B/all.prg $U ${a#\$} $B/$p.seg $([ $p = out ] && echo x) | tr '\n' ' '; echo; done
