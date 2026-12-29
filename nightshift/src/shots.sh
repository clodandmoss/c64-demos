#!/bin/bash
# shots.sh prg out.png frames: montage from the emulated machine, no board, 8 at a time
# Screenshots from the SID player's emulated C64 (--display-dump) at given frame
# numbers, pasted together into one PNG with PIL.
cd "$(dirname "$0")"; t=build/sh_$(basename $2 .png); C=${COLS:-3}
printf '%s\n' ${3//,/ } | xargs -P 8 -I{} sh -c "timeout 100 sidplayer -n -sc 3 --display-dump $t.{}.ppm --display-at {} -t \$(({}/50+2)) $1 </dev/null >$t.log 2>&1"
python3 - $t $2 $C ${3//,/ } <<'Q'
import sys; from PIL import Image
a=[Image.open('%s.%s.ppm'%(sys.argv[1],f)) for f in sys.argv[4:]]; c=int(sys.argv[3]); w,h=a[0].size; o=Image.new('RGB',(w*c,h*-(-len(a)//c)))
for i,x in enumerate(a): o.paste(x,(i%c*w,i//c*h))
o.save(sys.argv[2])
Q
