;
; The third view, "the rose" (the clock): the 120 rows lie around a circle, 4 angle steps per row
; = 480 steps per turn. The five bells are five lines; the radius is the place of the bell in the
; row. Ten rows = one lead = one of twelve petals. Drawn directly into the hires bitmap at $E000
; while the music plays; it never erases.

; ---- the rose: 120 rows around the clock, 480 steps of angle ----
; these addresses reuse zero page that the rope view used
; zero page of the main part, free again after the ropes
ra      = $20           ; radius
an      = $21           ; angle 0 to 479, word
xx      = $23           ; result of the polar routine, word and byte
yy      = $25
x0      = $26           ; line from, 5 strands in lx, lxh, lyy
x0h     = $27
y0      = $28
dx      = $29
dy      = $2a
er      = $2b
bm      = $2c
pt      = $2d           ; word
rr      = $2f           ; row of the rose
sg      = $30           ; quarter in the row, 0 to 3
ln      = $31           ; lane
rk      = $32
cl      = $33           ; colour byte of the strand
pw      = $34           ; word, path
sp1     = $36           ; word, screen
wide    = $38
bel     = $39
tgt     = $3a           ; quarters to be drawn, word
don     = $3c           ; quarters drawn, word
sgy     = $3e

; i_rose: switch to the clock: hires bitmap in bank 3, screen all blue
i_rose  sei
        lda #2
        sta scene
        lda #$04
        sta v11
        lda #0
        sta sen
        sta don
        sta don+1
        sta rr
        sta sg
        lda #255
        sta strk
        cli
        jsr clrall
        ldx #0
        lda #$60
-       .for i = 0, i < 4, i += 1
        sta SCRB+i*250,x
        .next
        inx
        cpx #250
        bne -
        ldx #4
-       txa
        sta gcur,x
        dex
        bpl -
        jsr rstart
        sei
        lda #$3b
        sta v11
        lda #$08
        sta v16
        lda #0
        sta vdd
        lda #1
        sta shown
        cli
        rts

; rstart: all strands begin at angle 0 (12 o'clock) at their place
; start points of the strands at 12 o'clock
rstart  ldx #4
-       ldy lanex,x
        lda rad,y
        sta ra
        stx ln
        lda #0
        sta an
        sta an+1
        jsr polar
        ldx ln
        lda xx
        sta lx,x
        lda xx+1
        sta lxh,x
        lda yy
        sta lyy,x
        dex
        bpl -
        rts
lanex   .byte 16,48,80,112,144          ; radius index of the five places (x positions of the rope lanes)

; t_rose (main loop): draw up to where the music is. After the last change, chime the hour.
; main part: draw until the music is reached, at first many rows at once
t_rose  lda trow
        cmp #PRE+120
        bcs +
-       jmp _m0
; trow 136-139: twelve strokes, one every second blow: recolour one hour sector
+       cmp #PRE+124
        bcs -
        sbc #PRE+119            ; stroke = blow / 2 of four rows of rounds
        sta t0
        asl a
        adc t0
        sta t0
        lda blow
        lsr a
        bcs -
        adc t0
        cmp strk
        beq -
        sta strk
        jsr gild
; target in quarter rows = 4 * row + (frame in row) / 12
_m0     lda trow
        sec
        sbc #PRE
        bcs +
        rts
+       cmp #120
        bcc +
        lda #119
        ldx #47
        bne _t
+       ldx s8
_t      stx t0                  ; quarters = 4 * row + s / 12
        ldy #0
        sty tgt+1
        asl a
        rol tgt+1
        asl a
        rol tgt+1
        sta tgt
        txa
-       cmp #12
        bcc +
        sbc #12
        inc tgt
        bne -
        inc tgt+1
        jmp -
+       ldx #6                  ; at most 6 quarters a visit ; limit per call, so the main loop stays alive while catching up
        stx t3
_m      lda don+1
        cmp tgt+1
        bne +
        lda don
        cmp tgt
+       bcc _q
        rts
_q      jsr quart
        dec t3
        bne _m
        rts

; gild: hour sector number strk (low nibble of blue.bin, one byte per screen cell): cells of the
; treble (white, $10) turn yellow, the others go back to blue
; one stroke of the clock: the petal of this hour turns to gold, the rest of the hour to blue
gild    lda #<SCRB
        sta sp1
        sta pw
        lda #>SCRB
        sta sp1+1
        lda #<blue
        sta pw
        lda #>blue
        sta pw+1
        ldx #4
        ldy #0
_l      lda (pw),y
        and #$0f
        cmp strk
        bne _n
        lda (sp1),y
        cmp #$10
        bne _b
        lda #$70
        bne _s
_b      lda (pw),y
        and #$f0
_s      sta (sp1),y
_n      iny
        bne _l
        inc pw+1
        inc sp1+1
        dex
        bne _l
        rts

; quart: draw the next quarter of a row for all five strands
; one quarter of a row, five strands
quart   lda sg
        bne _o
; at the start of a row: apply the change to gcur, cool down old leads, look up the row's shape
        lda rr
        beq +
        sec
        sbc #1
        jsr gchg
        lda rr                  ; a new lead: let the last one but one cool down
        jsr lead
+       lda rr
        clc
        adc #PRE
        jsr kindof
        sta rk
_o      lda don
        clc
        adc #1
        sta an
        lda don+1
        adc #0
        sta an+1
; for lanes 4..0: radius = the rope path of this shape (the same tables as the rope view), sampled
; at 12, 24, 36 of 48 lines
        ldx #4
_l      stx ln
        lda gcur,x
        sta bel
        ldy rk                  ; path + kind * 288 + lane * 48 + 12 * (quarter + 1)
        lda sg
        cmp #3
        beq _end
        lda k288l,y
        ldy ln
        clc
        adc l48,y
        sta pw
        ldy rk
        lda k288h,y
        adc #0
        sta pw+1
        ldy sg
        lda s12,y
        tay
        lda (pw),y
        jmp _r
; last quarter: the path ends exactly on the destination lane ("to" table per kind).
; Note: for kind 6 the LDA #3 is never reached: LDA #0 sets Z, so BEQ + is always taken and
; kind 6 uses the row of kind 0.
_end    lda rk                  ; the last quarter ends on the lane
        cmp #4
        bcc +
        beq _st
; Fixed 2026-12-25: was cmp #5 / lda #0 / bcc + / beq + / lda #3; lda #0 sets Z, so kind 6 also got 0.
        cmp #6                  ; kind 5 -> 0, kind 6 (last change) -> 3
        lda #0
        bcc +
        lda #3
        nop                     ; same size as before (the old beq after lda #0 always gave 0)
        nop
+       asl a
        sta t0
        asl a
        adc t0
        adc ln
        tay
        lda to,y
        tay
        lda lanex,y
        bne _r
_st     ldy ln
        lda lanex,y
_r      tay
        lda rad,y
        sta ra
        jsr polar
; line from the previous end of this bell's strand to the new point
        ldx bel
        lda lx,x
        sta x0
        lda lxh,x
        sta x0h
        lda lyy,x
        sta y0
        lda xx
        sta lx,x
        lda xx+1
        sta lxh,x
        lda yy
        sta lyy,x
; colour byte: high nibble = pixel colour. Treble white and two dots wide
        lda collt,x
        asl a
        asl a
        asl a
        asl a
        sta cl
        lda #0
        cpx #0
        bne +
        lda #$10
        sta cl
        lda #1
+       sta wide
        jsr line
        ldx ln
        dex
        bmi +
        jmp _l
+       inc don
        bne +
        inc don+1
+       inc sg
        lda sg
        cmp #4
        bne +
        lda #0
        sta sg
        inc rr
+       rts
; offsets into the paths, per kind and lane
s12     .byte 12,24,36
l48     .byte 0,48,96,144,192
k288l   .for i = 0, i < 7, i += 1
        .byte <(pathd+i*288)
        .next
k288h   .for i = 0, i < 7, i += 1
        .byte >(pathd+i*288)
        .next
; destination place of each lane for kinds 0..3 (6 entries each)
to      .byte 1,0,3,2,4,5, 0,2,1,4,3,5, 0,1,3,2,4,5, 0,2,1,3,4,5
strk    .byte 255
lx      .fill 6
lxh     .fill 6
lyy     .fill 6

; lead: at the start of each new lead (row 10, 20, ..) repaint all cells that are not the
; treble's in the blue of blue.bin
; lead ends: everything but the treble turns blue
lead    ldx #0
-       cmp #10
        beq +
        bcc _x
        sbc #10
        jmp -
+       ldx #0
-       .for i = 0, i < 4, i += 1
        lda SCRB+i*250,x
        cmp #$10
        beq +
        lda blue+i*250,x
        and #$f0
        sta SCRB+i*250,x
+       .next
        inx
        cpx #250
        bne -
_x      rts

; polar: angle "an" (0..479) and radius "ra" -> point. Quadrant = an / 120, sine table for the
; rest, both products by mulra.
; ra, an -> xx = 160 + ra * sin, yy = CY - ra * cos
polar   lda an+1                ; quadrant and rest
        lsr a
        lda an
        ldx #0
        bcs _hi
_lo     cmp #120
        bcc _ok
        sbc #120
        inx
        bne _lo
_hi     inx                     ; 256 = 2 * 120 + 16 ; high byte set: add 256 = 2 * 120 + 16
        inx
        clc
        adc #16
        bcs +
        cmp #120
        bcc _ok
+       sbc #120
        inx
_ok     cpx #4
        bcc +
        ldx #0
+       stx t0
        sta t1
        lda #120
        sec
        sbc t1
        sta t2
        ldy t1                  ; sine of the rest
        lda sinq,y
        jsr mulra
        sta t1
        ldy t2
        lda sinq,y
        jsr mulra
        sta t2
        ldx t0
        beq _q0
        dex
        beq _q1
        dex
        beq _q2
        lda t1                  ; 270 to 360: sin = -cos r, cos = sin r
        ldx t2
        jmp _minus
_q0     ldx t2                  ; sin = sin r, cos = cos r
        lda t1
        jmp _pup
_q1     ldx t1                  ; sin = cos r, cos = -sin r
        lda t2
        jsr _right
        txa
        jmp _down
_q2     lda t2                  ; sin = -sin r, cos = -cos r
        ldx t1
        pha
        jsr _left
        pla
        jmp _down
_minus  pha
        jsr _left
        pla
        jmp _up
_pup    jsr _right
        txa
_up     sta t1
        lda #CY
        sec
        sbc t1
        sta yy
        rts
_down   clc
        adc #CY
        sta yy
        rts
_right  clc
        adc #160
        sta xx
        lda #0
        adc #0
        sta xx+1
        rts
_left   stx t1
        lda #160
        sec
        sbc t1
        sta xx
        lda #0
        sta xx+1
        rts

; mulra: A * ra / 256, rounded, with quarter squares: a*b = (a+b)^2/4 - (a-b)^2/4
; (tables sql/sqh hold i*i/4)
; A * ra / 256, rounded, by quarter squares
mulra   sta sgy
        clc
        adc ra
        tax
        bcs _b
        lda sql,x
        sta er
        lda sqh,x
        jmp _s
_b      lda sql+256,x
        sta er
        lda sqh+256,x
_s      sta dx
        lda sgy
        sec
        sbc ra
        bcs +
        eor #$ff
        adc #1
+       tax
        lda er
        sec
        sbc sql,x
        sta er
        lda dx
        sbc sqh,x
        asl er
        adc #0
        rts

; line: integer line (Bresenham) from x0,y0 to xx,yy. Points are swapped so that y only grows.
; X is 9 bits (0..319).
; line from x0,y0 to xx,yy in the picture at $e000
line    lda yy                  ; always downwards
        cmp y0
        bcs +
        ldx y0
        sta y0
        stx yy
        lda xx
        ldx x0
        sta x0
        stx xx
        lda xx+1
        ldx x0h
        sta x0h
        stx xx+1
+       lda yy
        sec
        sbc y0
        sta dy
        lda xx
        sec
        sbc x0
        sta dx
        lda xx+1
        sbc x0h
        bcs _pos
        lda dx
        eor #$ff
        clc
        adc #1
        sta dx
        lda #$ff
        bne _dir
_pos    lda #1
_dir    sta sgy                 ; step in x
        lda dx
        cmp dy
        bcc _steep
        lsr a
        sta er
        ldx dx
_f      stx t1
        jsr dot
        ldx t1
        beq _x
        dex
        jsr _sx
        lda er
        sec
        sbc dy
        sta er
        bcs _f
        adc dx
        sta er
        inc y0
        jmp _f
_steep  lda dy
        lsr a
        sta er
        ldx dy
_g      stx t1
        jsr dot
        ldx t1
        beq _x
        dex
        inc y0
        lda er
        sec
        sbc dx
        sta er
        bcs _g
        adc dy
        sta er
        jsr _sx
        jmp _g
_x      rts
_sx     lda sgy
        bmi +
        inc x0
        bne _sr
        inc x0h
_sr     rts
+       lda x0
        bne +
        dec x0h
+       dec x0
+       rts

; dot: set one pixel and give its 8x8 cell the strand colour. A white cell belongs to the treble
; and is not touched by other bells. The treble clears a cell it takes over and draws 2 wide.
; dot at x0,y0 with the colour of the strand. A cell of the treble holds the treble alone
dot     ldy y0
        lda x0
        and #$f8
        clc
        adc ylo,y
        sta pt
        lda yhi,y
        adc x0h
        sta pt+1
        lda x0
        and #7
        tax
        jsr cell
        lda wide
        bne _t
        lda (sp1),y
        cmp #$10
        beq _x
        lda cl
        sta (sp1),y
        lda (pt),y
        ora mask,x
        sta (pt),y
_x      rts
_t      lda (sp1),y
        cmp #$10
        beq +
        jsr empty
+       lda (pt),y
        ora mask,x
        cpx #7                  ; two dots wide
        beq +
        ora mask+1,x
        sta (pt),y
        rts
+       sta (pt),y
        lda pt
        clc
        adc #8
        sta pt
        bcc +
        inc pt+1
+       jsr cell
        lda (sp1),y
        cmp #$10
        beq +
        jsr empty
+       lda (pt),y
        ora #$80
        sta (pt),y
        rts
; the cell at sp1 becomes white and empty
empty   lda #$10
        sta (sp1),y
        lda pt
        pha
        and #$f8
        sta pt
        lda #0
        ldy #7
-       sta (pt),y
        dey
        bpl -
        iny
        pla
        sta pt
        rts
; cell: screen address belonging to bitmap address pt
cell    lda pt+1                ; cell = (pt - $e000) / 8
        sec
        sbc #$e0
        sta sp1+1
        lda pt
        lsr sp1+1
        ror a
        lsr sp1+1
        ror a
        lsr sp1+1
        ror a
        sta sp1
        lda sp1+1
        ora #>SCRB
        sta sp1+1
        ldy #0
        rts

; q_rose (interrupt): a bob sprite at the end of each strand (the hand of the clock) and the
; tenor bell hanging in the middle
; sprites of the rose: five bobs are the hand of the clock, the tenor hangs in the middle
q_rose  lda #0
        sta sxm
        sta sen
        sta smc
        ldx #4
_b      lda flash,x             ; a struck bob jumps aside
        lsr a
        clc
        adc lx,x                ; end of the strand of bell x
        clc
        adc #12
        sta sx,x
        lda lxh,x
        adc #0
        beq +
        lda sxm
        ora bits,x
        sta sxm
+       lda lyy,x
        clc
        adc #34
        sta sy,x
        lda #BOBP
        sta sp,x
        lda flash,x
        beq +
        lda #1
        bne _c
+       lda collt,x
_c      sta sc,x
        dex
        bpl _b
        lda #$1f
        sta sen
; tenor: swing animation frame
_ten    ldy sw+5
        lda swing,y
        eor dir+5
        tay
        sta sp+5
        lda belldx,y
        clc
        adc #172
        sta sx+5
        lda #122
        sta sy+5
        lda #1
        sta sc+5
        lda sen
        ora #$20
        sta sen
        sta smc
        rts

        .include "fline.asm"
