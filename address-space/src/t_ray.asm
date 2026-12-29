        ; Test wrapper: draw one picture into screen $0400 and return (used by t_ray.py).
        .cpu "6502"
SCRA = $0400
SCRB = $0800
* = $1000
        lda #>SCRA
        jsr target
        jsr render
        rts
        .include "ray.asm"
        .align 256
        .include "build/tables.asm"
