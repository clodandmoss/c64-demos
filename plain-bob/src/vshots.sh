#!/bin/bash
# Screenshots from sandboxed VICE at given seconds, side by side.
# Use: vshots.sh program.prg out.png 5,10,20 (options in $X, name prefix in $T).

# vshots.sh prg out.png seconds,seconds..: accurate pictures from sandboxed VICE, side by side, no board
cd "$(dirname "$0")"; export d=$1 T X; o=$2
one(){ h=$PWD/build/vh_${T}$1; mkdir -p $h; HOME=$h XDG_CONFIG_HOME=$h XDG_STATE_HOME=$h SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 100 nice bwrap --bind / / --dev /dev --proc /proc $(readlink -f ~/.local/bin/x64sc-sdl2) -default +sound -warp -limitcycles $((($1+3)*985248)) -exitscreenshot $PWD/build/vs_${T}$1.png $X -autostartprgmode 1 $d >build/vs_${T}$1.log 2>&1; }
export -f one; printf '%s\n' ${3//,/ } | xargs -P 8 -I{} bash -c 'one {}'
python3 - $o ${COLS:-3} ${3//,/ } <<'Q'
import sys; from PIL import Image
a=[Image.open('build/vs_'+__import__('os').environ.get('T','')+'%s.png'%f).convert('RGB') for f in sys.argv[3:]]; c=int(sys.argv[2]); w,h=a[0].size; o=Image.new('RGB',(w*c,h*-(-len(a)//c)))
for i,x in enumerate(a): o.paste(x,(i%c*w,i//c*h))
o.save(sys.argv[1])
Q
