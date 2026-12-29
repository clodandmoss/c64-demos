#!/bin/bash
# vice.sh name seconds: accurate VIC picture. One VICE at a time, no board access
# One screenshot from VICE (accurate VIC-II). flock keeps a single VICE at a time.
cd "$(dirname "$0")"; o=$PWD/build/v_$1; mkdir -p $o; cp build/nightshift.prg $o/test.prg; mkdir -p build/vicehome
# -sfxse -sfxsetype 3812: Sound Expander with a YM3812, needed for the FM voices.
X=$HOME/.local/bin/x64sc-sdl2; exec 9>build/vice.lock; flock 9
HOME=$PWD/build/vicehome XDG_CONFIG_HOME=$HOME XDG_STATE_HOME=$HOME SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 55 \
 bwrap --bind / / --dev /dev --proc /proc $X -default +sound -warp -limitcycles $((($2+3)*985248)) -exitscreenshot $o/vice.png -sfxse -sfxsetype 3812 -autostartprgmode 1 $o/test.prg >$o/vice.log 2>&1
grep -i sidplayer $o/vice.log | head -3; /bin/ls -l $o/vice.png
