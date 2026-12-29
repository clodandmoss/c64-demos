; curtain-call/cal.asm : stand-alone calibration program, not part of the show.
; Plays noise through the band-pass of each SID at 32 cutoff values, half a
; second each, so a recording shows which frequency a $d416 value gives on the
; board. First SID 1 and SID 3, then SID 2.
; Noise through the band filter of each SID, 32 cutoffs of half a second: first SID 1 (left) with SID 3 (right), then SID 2
        * = $0801
        .word _e, 2026
        .byte $9e
        .text "2061"
        .byte 0
_e      .word 0
        sei
        lda #$7f
        sta $dc0d
; clear the three SIDs
        ldx #$18
        lda #0
-       sta $d400,x
        sta $d420,x
        sta $d440,x
        dex
        bpl -
        lda #$f0                        ; sustain 15
        sta $d406
        sta $d426
        sta $d446
        lda #$ff                        ; noise pitch high
        sta $d401
        sta $d421
        sta $d441
        lda #$f1                        ; $d417: resonance 15, voice 1 through the filter
        sta $d417
        sta $d437
        sta $d457
        lda #$2f                        ; $d418: band pass, volume 15
        sta $d418
        sta $d458
        lda #$81                        ; noise, gate on
        sta $d404
        sta $d444
        jsr sweep
        lda #$20
        sta $d418
        sta $d458
        lda #$2f
        sta $d438
        lda #$81
        sta $d424
        jsr sweep
        lda #0
        sta $d418
        sta $d438
        sta $d458
        jmp *
; sweep: cutoff = step*8 + 4, held for 25 frames (waits for line $80)
sweep   ldy #0
_a      tya
        asl a
        asl a
        asl a
        ora #4
        sta $d416
        sta $d436
        sta $d456
        ldx #25
_b      lda #$80
-       cmp $d012
        bne -
-       cmp $d012
        beq -
        dex
        bne _b
        iny
        cpy #32
        bne _a
        rts
