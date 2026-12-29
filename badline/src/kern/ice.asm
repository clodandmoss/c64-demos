; ==== PART 3 "black ice". Frame generated: build/ice_frame.asm. Bitmap (black) at $e000. ====
; Part 3: black ice. The picture is black on black. A sprite beam, the collision register and nothing else find it
        .cpu "6502"
        .include "zp.inc"
        .include "macros.inc"
        .include "../build/core.inc"
hit     = t0            ; 25 answers
cc      = t0+25         ; column of the beam
fc      = t0+26         ; column that gets its colour
ac      = t0+27
agp     = t0+28
hm      = $c000         ; what is known: 6 rows of 40 in a page
        * = PART
        jmp init
        jmp frame
; init: empty the knowledge map at $c000 and set all screen colours to black
init    ldx #0
        txa
-
        .for k = 0, k < 5, k += 1
        sta hm+k*256,x
        .next
        .for k = 0, k < 4, k += 1
        sta $cc00+k*256,x
        .next
        inx
        bne -
        ; beam sprite data at $c800 (pointer $20): column of 8 pixels (middle of the first byte group)
        ldx #62         ; beam: 8 pixels wide
-       lda #0
        sta $c800,x
        dex
        bpl -
        ldx #60
-       lda #$ff
        sta $c800,x
        dex
        dex
        dex
        bpl -
        lda #$20
        sta $cff8
        ldx #29
        lda #0
-       sta t0,x
        dex
        bpl -
        lda #$3f
        sta $dd02
        lda $dd00
        and #$fc
        sta $dd00
        lda #$38        ; screen $cc00, bitmap $e000
        sta $d018
        lda #$c8
        sta $d016
        lda #13
        sta $d027
        lda #0
        sta $d01b
        sta $d01c
        sta $d01d
        sta $d010
        ; X position, Y, 8 bit flags: beam in front, hires, not X expanded
        lda #24
        sta $d000
        lda #218
        sta $d001
        lda #1
        sta $d017       ; twice as high
        sta d15
        lda #$3b
        sta d11
        rts
        .include "../build/ice_frame.asm"
        .include "../build/ice.inc"
        .cerror * > PAGES, "code too long"
        * = $e000
        .binary "../build/ice.bin"
