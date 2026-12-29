#!/bin/bash
# (ignore 1 N = skip the first N hits of breakpoint 1.)
# peek.sh PRG SECONDS ADDR HITS CMD...: stop in VICE at the given hit of ADDR, run monitor commands, print what they say
cd "$(dirname "$0")"; p=$(readlink -f "$1"); s=$2; a=$3; n=$4; shift 4; h=$PWD/../build/vh_peek; mkdir -p $h; : > $h/mon.log
{ echo "break exec \$$a"; [ $n -gt 0 ] && printf 'ignore 1 %x\n' $n; printf 'command 1 "%s"\n' "$(IFS=';'; echo "$*")"; } > $h/m.txt
HOME=$h XDG_CONFIG_HOME=$h XDG_STATE_HOME=$h SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 60 nice bwrap --bind / / --dev /dev --proc /proc $(readlink -f ~/.local/bin/x64sc-sdl2) -default -pal +sound -warp -limitcycles $((s*985248)) -moncommands $h/m.txt -monlog -monlogname $h/mon.log -autostartprgmode 1 -autostart $p > $h/out.log 2>&1
grep -a -v -i 'break\|setting\|execut\|ignore' $h/mon.log | cut -c1-100 | tail -n +3
