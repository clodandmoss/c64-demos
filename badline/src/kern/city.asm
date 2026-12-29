; ==== PART 1 "city", at PART ($1400). The frame itself is generated: build/frame.asm. ====
; VIC bank 3: sprites $c000, colour source $c800, screen $cc00, bitmap $e000, sky tables $a800.
; Part 1: night city. Badlines, line colours, line scroll, open upper and lower border, sprites in the border, between the layers and used three times
        .cpu "6502"
        .include "zp.inc"
        .include "macros.inc"
        .include "../build/core.inc"
SKY     = $a8
SPR     = $00           ; $c000
cp      = t0
tcol    = $02ff
        * = PART
        jmp init
        jmp frame
; copy the colour RAM picture
init    ldx #0
-
        .for k = 0, k < 4, k += 1
        lda $c800+k*256,x
        sta $d800+k*256,x
        .next
        inx
        bne -
        ; $dd02/$dd00: VIC bank 3 ($c000-$ffff)
        lda #$3f
        sta $dd02
        lda $dd00
        and #$fc        ; VIC bank 3
        sta $dd00
        lda #$38        ; screen $cc00, bitmap $e000
        sta $d018
        lda #$18
        sta $d016
        ; sprite setup: pointers at screen+$3f8, colour 3, Y = 22 (upper border)
        ldx #7
-       txa             ; sprite numbers SPR to SPR+7
        clc
        adc #SPR
        sta $cff8,x
        lda #3
        sta $d027,x
        txa
        asl a
        tay
        lda #22
        sta $d001,y
        lda tx,x
        sta $d000,y
        dex
        bpl -
        ; $d01d X expand, $d010 X bit 8 for sprites 6 and 7, $d01b sprites 0,1 behind the foreground
        lda #$ff
        sta $d01d
        lda #$c0
        sta $d010
        lda #3
        sta $d01b
        sta tcol
        lda #0
        sta $d01c
        sta $d017
        sta cp
        ; sky/rip: (pointer),y bases into the sky pages; SKY+fib selects the beat frame
        sta ripn
        sta sky
        lda #SKY
        sta sky+1
        sta rip+1
        lda #52
        sta rip
        ; $d011 = $3b bitmap mode, $d015 all sprites: applied by the core's sync just before the first frame
        lda #$3b
        sta d11
        lda #$ff
        sta d15
        rts
tx      .byte 25,76,129,180,213,248,43,144
        .include "../build/frame.asm"
        .include "../build/city.inc"
ripnext .byte 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0
        .cerror * > PAGES, "code too long"
        ; data placed at fixed addresses
        * = SKY*256
        .binary "../build/sky.bin"
        * = $c000
        .binary "../build/title.spr"
        * = $c800
        .binary "../build/city.col"
        * = $cc00
        .binary "../build/city.scr"
        * = $e000
        .binary "../build/city.bin"
