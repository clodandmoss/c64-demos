; ==== PART 4 "out" (hand written; the frame is generated: build/out_frame.asm). ====
; Data: out.inc at $a400, sprite shapes at $c000, $c400 and $e000.
; Part 4: out. No border, no badline, 104 sprites, and the samples go on
        .cpu "6502"
        .include "zp.inc"
        .include "macros.inc"
        .include "../build/core.inc"
barp    = t0            ; bar colours: page is the style, low byte the movement
sc      = t0+2          ; scene
c1      = t0+3          ; colours of the three lines of text
c2      = t0+4
c3      = t0+5
c4      = t0+6          ; and of the small text
        * = PART
        jmp init
        jmp frame
; init: scene 0, colours black, sprites X expanded, all pointing at the empty sprite (POINTE)
init    lda #0
        sta sc
        sta barp
        sta $d017
        sta $d01b
        sta $d01c
        ldx #3
        sta c1,x
        dex
        bpl *-3
        lda #>bars0
        sta barp+1
        lda #$ff
        sta $d01d
        sta d15
        ; $d010: sprites 0, 6, 7 have X above 255
        lda #$c1        ; sprites 0, 6 and 7 are right of 255 for the VIC, 0 starts in the left border
        sta $d010
        ldx #7
-       lda #POINTE
        sta $c3f8,x
        sta $cff8,x
        lda #0
        sta $d027,x
        dex
        bpl -
        ldx #14
-       lda #17
        sta $d001,x
        dex
        dex
        bpl -
        lda #$3f
        sta $dd02
        lda $dd00
        and #$fc
        sta $dd00
        ; $d018 = $31, bank 3; $d011 = $0b: screen still off (no badlines)
        lda #$31
        sta $d018
        lda #$c8
        sta $d016
        lda #$0b
        sta d11
        rts
        .include "../build/out_frame.asm"
; half[pos]: offset into the running order: (bar*8 + beat*2 + half beat) modulo 256, bar 40 = 0
half    .for k = 0, k < 92, k += 1
        .byte (192+(k/23)*2+((k%23) >= 11 ? 1 : 0)) & 255  ; bar 40 * 8 = 64
        .next
        .cerror * > PAGES, "code too long"
        * = $a400
        .include "../build/out.inc"
        .cerror * > $bfff, "tables too long"
        * = $c000
        .binary "../build/out_lo.bin"
        * = $c400
        .binary "../build/out_mi.bin"
        * = $e000
        .binary "../build/out_hi.bin"
