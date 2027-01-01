#!/bin/bash
# Takes VICE screenshots at several points in time (parallel, one VICE per time) and glues them into one picture.
# vshots.sh prg out.png seconds,seconds..: accurate pictures from sandboxed VICE, side by side, no board
cd "$(dirname "$0")"; export d=$1; o=$2
# limitcycles = (seconds+3) * PAL clock 985248: VICE stops there and writes the screenshot.
one(){ h=$PWD/build/vh_$1; mkdir -p $h; HOME=$h XDG_CONFIG_HOME=$h XDG_STATE_HOME=$h SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 250 nice bwrap --bind / / --dev /dev --proc /proc $(readlink -f ~/.local/bin/x64sc-sdl2) -default +sound -warp -limitcycles $((($1+3)*985248)) -exitscreenshot $PWD/build/vs_$1.png -sfxse -sfxsetype 3812 -autostartprgmode 1 $d >build/vs_$1.log 2>&1; }
export -f one; printf '%s\n' ${3//,/ } | xargs -P 8 -I{} bash -c 'one {}'
python3 - $o ${COLS:-3} ${3//,/ } <<'Q'
import sys; from PIL import Image
a=[Image.open('build/vs_%s.png'%f).convert('RGB') for f in sys.argv[3:]]; c=int(sys.argv[2]); w,h=a[0].size; o=Image.new('RGB',(w*c,h*-(-len(a)//c)))
for i,x in enumerate(a): o.paste(x,(i%c*w,i//c*h))
o.save(sys.argv[1])
Q
