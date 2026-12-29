#!/bin/bash
# vice.sh PRG SECONDS OUT.png [ADDR...]: sandboxed VICE, no sound, picture at the end, raster line and cycle at each ADDR
# 'trace exec' on the given addresses logs raster line and cycle each time they are reached: the proof
# that every frame starts on line 16 cycle 0. bwrap + own HOME keeps VICE away from the real config.
cd "$(dirname "$0")"; p=$(readlink -f "$1"); s=$2; o=$(readlink -m "$3"); shift 3; t=$(basename "$o" .png)
h=$PWD/../build/vh_$t; mkdir -p $h; m=$h/mon.txt; : > $m
for a in "$@"; do echo "trace exec \$$a"; done >> $m; : > $h/mon.log
HOME=$h XDG_CONFIG_HOME=$h XDG_STATE_HOME=$h SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 60 nice bwrap --bind / / --dev /dev --proc /proc $(readlink -f ~/.local/bin/x64sc-sdl2) -default -pal +sound -warp -jamaction 5 -limitcycles $((s*985248)) -exitscreenshot $o -moncommands $m -monlog -monlogname $h/mon.log -autostartprgmode 1 -autostart $p > $h/out.log 2>&1
grep -a -h 'JAM at' $h/out.log $h/mon.log | head -2
grep -a '(Trace' $h/mon.log | sed 's/  */ /g; s/[(),]//g' | awk '{k=$4" line "$5" cycle "$6; sub("/.*","",$5); sub("/.*","",$6); k=$4" line "$5" cycle "$6; n[k]++} END {for (k in n) print n[k],"times",k}' | sort -rn | head -${ROWS:-6}
