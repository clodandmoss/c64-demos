; ==== PART 2 "63 cycles". Frame generated: build/steal_frame.asm, tables: build/steal.inc at $c000. ====
; Text mode, VIC bank 3, screen $cc00, character set copied from ROM to RAM at $e000.
; Part 2: the badline. Colour changes inside a line, black where the CPU stands still, columns follow the SID registers
        .cpu "6502"
        .include "zp.inc"
        .include "macros.inc"
        .include "../build/core.inc"
hh      = t0            ; six heights
tp      = t0+6
tg      = t0+8
tcol    = $02ff
        * = PART
        jmp init
        jmp frame
init    ldx #0
; clear screen, colour RAM cyan, the middle text row white
-       lda #32
        .for k = 0, k < 4, k += 1
        sta $cc00+k*250,x
        .next
        lda #3
        .for k = 0, k < 4, k += 1
        sta $d800+k*250,x
        .next
        inx
        bne -
        ldx #39
        lda #1
-       sta $d800+12*40,x
        dex
        bpl -
        ; $01 = $31: character ROM visible at $d000, copy 512 bytes, then $35 again
        lda #$31        ; letters from the character ROM. Not $33: the KERNAL would come in with its own interrupt vector
        sta 1
        ldx #0
-
        .for k = 0, k < 2, k += 1
        lda $d000+k*256,x
        sta $e000+k*256,x
        .next
        inx
        bne -
        lda #$35
        sta 1
        lda #$3f
        sta $dd02
        lda $dd00
        and #$fc
        sta $dd00
        lda #$38        ; screen $cc00, letters $e000
        sta $d018
        lda #$c8
        sta $d016
        ; the six column heights start at 0
        ldx #5
        lda #0
-       sta hh,x
        dex
        bpl -
        sta tcol
        sta d15
        lda #$1b
        sta d11
        rts
        .include "../build/steal_frame.asm"
        .cerror * > PAGES, "code too long"
        * = $c000
        .include "../build/steal.inc"
        .cerror * > $cc00, "tables too long"
