;
; Included by scenes.asm. fline: fast line from (e0, e0+1) to (e8, e8+1), x and y one byte each,
; into the hidden bitmap of the solid. clear: erase only the disc where corners can be.
;
; Trick: the pointer z is set so that Y runs from $F8 to $FF inside a character cell. INY/BNE
; then detects the step into the next cell row without a compare; only then 320 is added.
; lm = pixel mask, rotated for a step in x; a carry out of the mask means next cell (+/- 8).
; Four inner loops: steep or flat, going right or left.

; fast line from e0 to e8. y counts from $f8 to $ff in a cell
fline   .block
        lda e8+1                ; always downwards
        cmp e0+1
        bcs +
        ldx e0+1
        sta e0+1
        stx e8+1
        lda e8
        ldx e0
        sta e0
        stx e8
+       lda e8+1
        sec
        sbc e0+1
        sta ldy1
        ldx #0
        lda e8
        sec
        sbc e0
        bcs +
        eor #$ff
        adc #1
        inx
+       sta ldx1
        stx lft
; z = bitmap address of the first pixel, minus $F8 (compensated by Y = (y and 7) or $F8)
        ldy e0+1
        ldx e0
        lda ylo,y
        and #$f8
        clc
        adc x8,x
        sta z
h       lda yhi,y                       ; patched by "bank": high byte table of the hidden bank
        adc #0
        sta z+1
        lda z
        sec
        sbc #$f8
        sta z
        bcs +
        dec z+1
+       lda mask,x
        sta lm
        tya
        ora #$f8
        tay
        lda ldx1
        cmp ldy1
; steep: more lines than columns
        bcs _flat
        ldx ldy1                ; steep: one dot a line
        lda ldy1
        lsr a
        sta ler
        inx
        lda lft
        beq _s
        jmp _t
_flat   tax
        lsr a
        sta ler
        inx
        lda lft
        beq _f
        jmp _g
_x      rts
; _s: steep, x to the right
_s      lda (z),y
        ora lm
        sta (z),y
        dex
        beq _x
        iny
        bne +
        ldy #$f8
        lda z
        clc
        adc #<320
        sta z
        lda z+1
        adc #>320
        sta z+1
+       lda ler
        sec
        sbc ldx1
        sta ler
        bcs _s
        adc ldy1
        sta ler
        lsr lm                          ; mask moves one pixel right, over into the next cell
        bcc +
        ror lm
        lda z
        clc
        adc #8
        sta z
        bcc +
        inc z+1
+       jmp _s
; _f: flat, x to the right
_f      lda (z),y
        ora lm
        sta (z),y
        dex
        beq _x
        lsr lm
        bcc +
        ror lm
        lda z
        clc
        adc #8
        sta z
        bcc +
        inc z+1
+       lda ler
        sec
        sbc ldy1
        sta ler
        bcs _f
        adc ldx1
        sta ler
        iny
        bne _f
        ldy #$f8
        lda z
        clc
        adc #<320
        sta z
        lda z+1
        adc #>320
        sta z+1
        jmp _f
_y      rts
; _t: steep, to the left
_t      lda (z),y
        ora lm
        sta (z),y
        dex
        beq _y
        iny
        bne +
        ldy #$f8
        lda z
        clc
        adc #<320
        sta z
        lda z+1
        adc #>320
        sta z+1
+       lda ler
        sec
        sbc ldx1
        sta ler
        bcs _t
        adc ldy1
        sta ler
        asl lm
        bcc +
        rol lm
        lda z
        sec
        sbc #8
        sta z
        bcs +
        dec z+1
+       jmp _t
; _g: flat, to the left
_g      lda (z),y
        ora lm
        sta (z),y
        dex
        beq _y
        asl lm
        bcc +
        rol lm
        lda z
        sec
        sbc #8
        sta z
        bcs +
        dec z+1
+       lda ler
        sec
        sbc ldy1
        sta ler
        bcs _g
        adc ldx1
        sta ler
        iny
        bne _g
        ldy #$f8
        lda z
        clc
        adc #<320
        sta z
        lda z+1
        adc #>320
        sta z+1
        jmp _g
        .endblock
; clear: zero the bitmap columns that the solid can touch, in five strips of different height.
; bkx = 0 clears bank 3, otherwise bank 1.
; the hidden picture is emptied, only the disc in which corners can be
clear   lda bkx
        beq +
        jmp _a
+
        ldx #48
-       .for i = 0, i <= 20, i += 1
        sta BMB+80+i*320,x
        .next
        inx
        cpx #112
        bne -
        ldx #32
-       .for i = 1, i <= 19, i += 1
        sta BMB+80+i*320,x
        .next
        inx
        cpx #48
        bne -
        ldx #112
-       .for i = 1, i <= 19, i += 1
        sta BMB+80+i*320,x
        .next
        inx
        cpx #128
        bne -
        ldx #16
-       .for i = 2, i <= 18, i += 1
        sta BMB+80+i*320,x
        .next
        inx
        cpx #32
        bne -
        ldx #128
-       .for i = 2, i <= 18, i += 1
        sta BMB+80+i*320,x
        .next
        inx
        cpx #144
        bne -
        ldx #0
-       .for i = 4, i <= 16, i += 1
        sta BMB+80+i*320,x
        .next
        inx
        cpx #16
        bne -
        ldx #144
-       .for i = 4, i <= 16, i += 1
        sta BMB+80+i*320,x
        .next
        inx
        cpx #160
        bne -
        rts
_a      lda #0
        ldx #48
-       .for i = 0, i <= 20, i += 1
        sta BMA+80+i*320,x
        .next
        inx
        cpx #112
        bne -
        ldx #32
-       .for i = 1, i <= 19, i += 1
        sta BMA+80+i*320,x
        .next
        inx
        cpx #48
        bne -
        ldx #112
-       .for i = 1, i <= 19, i += 1
        sta BMA+80+i*320,x
        .next
        inx
        cpx #128
        bne -
        ldx #16
-       .for i = 2, i <= 18, i += 1
        sta BMA+80+i*320,x
        .next
        inx
        cpx #32
        bne -
        ldx #128
-       .for i = 2, i <= 18, i += 1
        sta BMA+80+i*320,x
        .next
        inx
        cpx #144
        bne -
        ldx #0
-       .for i = 4, i <= 16, i += 1
        sta BMA+80+i*320,x
        .next
        inx
        cpx #16
        bne -
        ldx #144
-       .for i = 4, i <= 16, i += 1
        sta BMA+80+i*320,x
        .next
        inx
        cpx #160
        bne -
        rts
