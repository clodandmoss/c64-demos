; tune.asm - the same sound as a player-only program for the .sid file.
; mk.sh assembles it to build/tune.prg and puts a PSID header in front.
; Jump table: $1000 init, $1003 play (once per frame).

        .include "vars.inc"
        .include "build/size.inc"
* = $1000
        jmp s_init
        jmp play
; play: if the piece has ended, initialise again, else play one frame.
play    lda over
        beq +
        jmp s_init
+       jmp s_play
        .include "sound.asm"
