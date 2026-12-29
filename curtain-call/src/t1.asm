; curtain-call/t1.asm : test program, the choir without the picture. One raster
; interrupt per frame calls sing; the border colour shows the mouth shape.
; The choir without a picture
        * = $0801
        .word _e, 2026
        .byte $9e
        .text "2061"
        .byte 0
_e      .word 0
        jmp go
        .include "zp.inc"
        .include "sing.asm"
go      sei
        lda #$7f
        sta $dc0d
        lda $dc0d
        lda #$35
        sta $01
; clear zero page from $02
        ldx #2
        lda #0
-       sta 0,x
        inx
        bne -
        jsr sinit
        lda #1
        sta singing
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #$1b                        ; normal text mode
        sta $d011
        lda #40
        sta $d012                       ; interrupt at line 40
        lda #1
        sta $d01a
        sta $d019
        cli
        jmp *
irq     pha
        txa
        pha
        tya
        pha
        lda #1
        sta $d019
        jsr sing
        lda mouth                       ; mouth shape as border colour
        sta $d020
        pla
        tay
        pla
        tax
        pla
        rti
