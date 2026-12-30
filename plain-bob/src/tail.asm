; The rest of the program layout, included at the end of main.asm:
; code up to $3FFF (with sin7.inc tables, page aligned), bank 1 video at $4000-$7FFF, the solid's
; generated code at $4C00 (between the screen and the bitmap), pictures and tables at $8000-$BFFF.
; px/py at $0200 hold the screen position of the 120 corners of the solid.

        .include "scenes.asm"
        .include "build/sin7.inc"
code3
        .cerror * > $4000, "code too long"
* = $4c00
        .include "build/solid.inc"
        .include "build/solidv.inc"
blue    .binary "build/blue.bin"
        .include "solid.asm"
code4
        .cerror * > $5ffe, "sums too long"
* = $8000
roped   .binary "build/ropes.bin"
ownd    .binary "build/owner.bin"
pathd   .binary "build/path.bin"
titd    .binary "build/title.bin"
digd    .binary "build/digits.bin"
sprd    .binary "build/spr.bin"
data2
        .include "build/tabs.inc"
data3
        .cerror * > $c000, "tables under the sprites of bank 3"
px      = $0200         ; corners and pearls on the screen
py      = $02c0
