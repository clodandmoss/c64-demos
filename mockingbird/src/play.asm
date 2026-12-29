; ============================================================================
; mockingbird/play.asm : the player used for learning by ear (ear.py builds it
; and starts it on the board through sidplayer). It plays build/frames.bin: per
; frame two register pictures of 18 bytes, the first for SID 1, the second
; for SID 3, without any picture on screen.
; ============================================================================
; Plays register pictures on two SIDs, 36 bytes each, 50 a second. A burst of noise before them says when they begin
        .cpu "6502"
p       = $02
n       = $04
old     = $06                   ; to $0b, sustain of each voice  ; last sustain value per voice (6 bytes)
* = $0801
        .word +, 2026
        .byte $9e
        .text "2061"
        .byte 0
+       .word 0
        sei
        lda #$35
        sta $01
        lda #0
        sta $d011
        sta $d020
        ldx #24
-       sta $d400,x
        sta $d420,x
        sta $d440,x
        dex
        bpl -
; clear silence of the three SIDs, then zero page p..old
        ldx #11
-       sta p,x
        dex
        bpl -
        lda #<data
        sta p
        lda #>data
        sta p+1
        lda #<FRAMES
        sta n
        lda #>FRAMES
        sta n+1
; wait for raster line 250 (bit 8 = 0)
loop    lda #250
-       cmp $d012
        bne -
        lda $d011
        bmi loop
; s_ = chip (0: $d400, 1: $d440), v_ = voice; all unrolled
        .for s_ := 0, s_ < 2, s_ += 1
        ldy #s_*18                      ; (overwritten below)
        .for v_ := 0, v_ < 3, v_ += 1
B_      := $d400+s_*$40+v_*7
        ldy #s_*18+v_*5
        lda (p),y                       ; frequency
        sta B_
        iny
        lda (p),y
        sta B_+1
        iny
        lda (p),y
        asl a                           ; pulse width byte to 12 bits
        asl a
        asl a
        asl a
        sta B_+2
        lda (p),y
        lsr a
        lsr a
        lsr a
        lsr a
        sta B_+3
        iny                             ; X = control without gate
        lda (p),y
        tax
        iny
        lda (p),y
        cmp old+s_*3+v_                 ; louder than last frame?
        beq +
        bcc +
        stx B_+4                ; louder: begin again  ; gate off first, so the envelope can rise
+       sta old+s_*3+v_
        sta B_+6
        inx                             ; control + 1 = gate on
        stx B_+4
        .endfor
; filter of this chip
        ldy #s_*18+15
        lda (p),y
        sta $d416+s_*$40
        iny
        lda (p),y
        sta $d417+s_*$40
        iny
        lda (p),y
        sta $d418+s_*$40
        .endfor
        lda p                           ; next frame, 36 bytes on
        clc
        adc #36
        sta p
        bcc +
        inc p+1
+       lda n                           ; count frames down
        bne +
        dec n+1
+       dec n
        lda n
        ora n+1
        beq +
        jmp loop
; end: volume 0 on both chips and stop
+       lda #0
        sta $d418
        sta $d458
-       jmp -
        .include "build/frames.inc"     ; FRAMES, written by ear.py
data    .binary "build/frames.bin"
        .cerror * > $d000, "too long"
