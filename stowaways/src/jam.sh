#!/bin/bash
# Test tool: start the disk/prg many times in VICE (dummy video/audio, inside bwrap so VICE cannot touch the
# real home) with random autostart delays, then count CPU JAM messages. -sfxse 3812 = SFX Sound Expander (FM).
# jam.sh disk.d64 seconds runs tag: random autostart delays in sandboxed VICE, count CPU jams
cd "$(dirname "$0")"; export d=$1 s=$2 g=$4
one(){ h=$PWD/build/vj_$1; mkdir -p $h; l=build/jam_${g}_$1.log
HOME=$h XDG_CONFIG_HOME=$h XDG_STATE_HOME=$h SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 200 nice bwrap --bind / / --dev /dev --proc /proc $(readlink -f ~/.local/bin/x64sc-sdl2) -default +sound -warp -seed $((${SEED:-1000}+$1*7919)) -jamaction 5 -limitcycles $((s*985248)) -exitscreenshot $PWD/build/jam_${g}_$1.png -sfxse -sfxsetype 3812 -autostart $d >$l 2>&1; r=$?
grep -aq 'JAM at' $l && echo "run $1: $(grep -a 'JAM at' $l | head -1)" || echo "run $1: ok rc $r"; }
export -f one; seq 1 $3 | xargs -P 10 -I{} bash -c 'one {}' | sort | sed 's/run [0-9]*: //' | sort | uniq -c
