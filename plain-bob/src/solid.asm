;
; The second view: the permutohedron. A row is a corner: coordinate i = place of bell i (-2..2).
; The 120 corners form a solid in four dimensions. The view plane is two 5-vectors a and b that
; turn with three angles (al, be, th); screen x = sum over bells of a[bell]*place, y the same
; with b. Because places are only -2..2, each term is a small table (tvx/tvy) and the sums are
; shared between corners by generated code (solid.py).
; Per picture: plane -> sums -> points -> clear -> pearls, ring, stars, ball. Double buffered.

; ---- the solid: 120 corners in four dimensions ----
; bells in the order 1 3 5 4 2, a turn of 72 degrees each
; tvx/tvy: for each of 5 positions the values -2a..+2a (16 bit), recomputed every picture
tvx     = $60           ; 5 places x 5 values, words
tvy     = $92
al      = $c4           ; angles, 256 a turn
be      = $c5
th      = $c6
sx1     = $c7           ; index into the sine
acl     = $c8
ach     = $c9
j0      = $ca
z       = $cb           ; word
bkx     = $cd           ; $80 for bank 1
npt     = $ce
row     = $cf
bx      = $d0           ; ball
by      = $d1
m1x     = $d2
m1y     = $d3
e0      = $d4           ; nine points of an edge, x and y
e1      = $d6
e2      = $d8
e3      = $da
e4      = $dc
e5      = $de
e6      = $e0
e7      = $e2
e8      = $e4
lead0   = $e6
ldx1    = $e7
ldy1    = $e8
ler     = $e9
lm      = $ea
lft     = $eb
; number of corners
NP      = 120

; i_solid: switch from ropes to solid: clear, colour the screens, first picture, then display on
i_solid sei
        lda #1
        sta scene
        lda #$04
        sta v11
        lda #0
        sta sen
        sta ready
        sta shown
        sta al
        sta be
        sta th
        lda #2
        sta vdd
        cli
        jsr clrall
        jsr glow
        jsr t_solid
        sei
        lda #$3b
        sta v11
        lda #$08
        sta v16
        cli
        rts

; glow: colour of each character cell by its distance from the centre (both screens).
; Distance is approximated as larger + smaller / 2.
; light: white in the middle, blue at the rim
glow    lda #<SCRA
        sta z
        lda #>SCRA
        sta z+1
        lda #0
        sta t0                  ; line
_r      ldy #0
_c      tya
        sec
        sbc #20
        bcs +
        eor #$ff
+       sta t1
        lda t0
        sec
        sbc #10
        bcs +
        eor #$ff
        adc #1
+       cmp t1                  ; distance = larger + half the smaller
        bcs +
        tax
        lda t1
        sta t2
        txa
        jmp ++
+       sta t2
        lda t1
+       lsr a
        clc
        adc t2
        cmp #12
        bcc +
        lda #11
+       tax
        lda glc,x
        sta (z),y
        tax
        lda z+1
        eor #$80
        sta z+1
        txa
        sta (z),y
        lda z+1
        eor #$80
        sta z+1
        iny
        cpy #40
        bne _c
        lda z
        clc
        adc #40
        sta z
        bcc +
        inc z+1
+       inc t0
        lda t0
        cmp #25
        bne _r
        rts
glc     .byte $10,$10,$10,$d0,$d0,$30,$30,$30,$e0,$e0,$e0,$60 ; white, light green, cyan, light blue, blue

; t_solid (main loop): make one picture into the hidden bank, then turn the angles by as much as
; the time that passed
t_solid lda trow
        cmp #PRE+80
        bcc +
        jmp i_rose                      ; scene over: on to the clock
+       lda ready
        beq +
        rts
+       lda trow
        sec
        sbc #PRE
        sta row
        jsr plane
        jsr sums
        jsr points
        lda shown               ; draw into the hidden one
        eor #1
        tax
        lda bkeor,x
        sta bkx
        jsr bank
        jsr clear
        jsr pearls
        jsr ring
        jsr stars
        jsr ball
        lda #1
        sta ready
        lda frame               ; turn by the time that has passed
        tax
        sec
        sbc then
        stx then
        tax
        beq +
; per frame: al += 80/256, be -= 150/256, th += 60/256 (fractions kept in alf, bef, thf)
-       lda alf
        clc
        adc #80
        sta alf
        bcc *+4                         ; *+4 jumps over the two-byte INC
        inc al
        lda bef
        clc
        adc #150
        sta bef
        bcc *+4
        dec be
        lda thf
        clc
        adc #60
        sta thf
        bcc *+4
        inc th
        dex
        bne -
+       rts
then    .byte 0
alf     .byte 0
bef     .byte 0
thf     .byte 0
bkeor   .byte $80,0

; plane: a_j = cos(th) cos(al + j*72) + sin(th) cos(be + 2j*72) and the same with sine for b_j.
; Angles are 256 per turn; ph1 = j*256/5, ph2 = 2j*256/5. A rotation in two planes of 4D at once.
; the two directions of view: tvx, tvy = a and b times -2 to 2
plane   lda #4
        sta j0
_j      ldx j0                  ; a = cos th cos(al + j) + sin th cos(be + 2j)
        lda ph1,x
        clc
        adc al
        sta sx1
        clc
        adc #64                         ; + 64 turns sine into cosine
        tax
        lda th
        clc
        adc #64
        tay
        jsr mulset
        ldx j0
        lda ph2,x
        clc
        adc be
        sta t3
        clc
        adc #64
        tax
        ldy th
        jsr muladd
        ldx j0
        ldy pofs,x
        ldx #0
        jsr mults
        ldx sx1                 ; b = cos th sin(al + j) + sin th sin(be + 2j)
        lda th
        clc
        adc #64
        tay
        jsr mulset
        ldx t3
        ldy th
        jsr muladd
        ldx j0
        ldy pofs,x
        ldx #1
        jsr mults
        dec j0
        bpl _j
        rts
; phase per place, and which place each bell gets (10 bytes per place)
ph1     .byte 0,51,102,154,205
ph2     .byte 0,102,205,51,154
pofs    .byte 0,20,40,30,10     ; place * 10

; mulset/muladd: ac = +- sin7(X) * sin7(Y) by quarter squares. sin7 holds |sin|, the sign is
; bit 7 of the angle index, so the signs differ when bit 7 of X eor Y is set.
mulset  lda #0
        sta acl
        sta ach
; ac += sin(X) * sin(Y), sines 0 to 127 with their sign in the index
muladd  txa
        sty t2
        eor t2
        sta t1                  ; bit 7: signs differ
        lda sin7,x
        sta t0
        clc
        adc sin7,y
        tax
        lda t0
        sec
        sbc sin7,y
        bcs +
        eor #$ff
        adc #1
+       tay
        lda sql,x
        sec
        sbc sql,y
        sta t0
        lda sqh,x
        sbc sqh,y
        ldy t1
        bmi _neg
        tay
        lda acl
        clc
        adc t0
        sta acl
        tya
        adc ach
        sta ach
        rts
_neg    sta t1
        lda acl
        sec
        sbc t0
        sta acl
        lda ach
        sbc t1
        sta ach
        rts
; mults: ac / 4 (arithmetic shift), then store -2, -1, 0, +1, +2 times it
; ac / 4 -> five multiples at tvx + Y or tvy + Y
mults   lda ach
        cmp #$80
        ror ach
        ror acl
        lda ach
        cmp #$80
        ror ach
        ror acl
        tya
        cpx #0
        beq +
        clc
        adc #tvy-tvx
+       tax
        lda acl                 ; +1
        sta tvx+6,x
        asl a
        sta tvx+8,x
        lda ach
        sta tvx+7,x
        rol a
        sta tvx+9,x
        lda #0
        sta tvx+4,x
        sta tvx+5,x
        sec
        sbc acl
        sta tvx+2,x
        lda #0
        sbc ach
        sta tvx+3,x
        lda tvx+2,x
        asl a
        sta tvx,x
        lda tvx+3,x
        rol a
        sta tvx+1,x
        rts

; points: screen position of 60 corners from the shared sums (high byte of the 16 bit sum), and
; of the 60 opposite ones by mirroring through the centre (160, 82)
; 60 corners from the sums, the other 60 lie opposite
points  ldx #59
-       stx t0
        ldy cpi,x
        lda cpj,x
        tax
        clc
        lda sbxl,y
        adc scxl,x                      ; centre x
        lda sbxh,y
        adc scxh,x
        clc
        adc #160
        sta t1
        clc
        lda sbyl,y
        adc scyl,x
        lda sbyh,y
        adc scyh,x
        clc
        adc #82
        ldx t0
        ldy cpr,x
        sta py,y
        sta t2
        lda t1
        sta px,y
        ldy cpm,x
        eor #$ff
        sec
        adc #<320                       ; 320 - x
        sta px,y
        lda t2
        eor #$ff
        sec
        adc #164                        ; 164 - y
        sta py,y
        dex
        bpl -
        rts

; pix: set the pixel at zero page \1,\2 in the hidden bitmap
; dot at \1,\2 (zero page) in the hidden picture, page of the table set by "bank"
pix     .macro
        ldy \2
        lda ylo,y
        sta z
h       lda yhi,y
        sta z+1
        ldx \1
        ldy x8,x
        lda (z),y
        ora mask,x
        sta (z),y
        .endm
; mid: \3 = average of \1 and \2
mid     .macro
        lda \1
        adc \2
        ror a
        sta \3
        .endm
; bank: patch the high byte of the y-table in every pixel routine: yhi = bank 3, next page = bank 1
bank    ldy #>yhi
        lda bkx
        beq +
        iny
+       .for p in d1, d2, d3, d4, d5, d6, d7
        sty p.h+2
        .next
        sty stars.h+2
        sty fline.h+2
        rts

; pearls: leads that were rung already: seven dots on each of their ten edges, the points are
; found by halving three times
; leads already rung: seven dots on every edge
pearls  lda row
        ldx #0
        sec
-       sbc #10
        bcc +
        inx
        bne -
+       lda tens,x              ; first corner of the lead being rung
        sta lead0
        bne +
        rts
+       ldx #0
_e      stx npt
        lda px,x
        sta e0
        lda py,x
        sta e0+1
        lda nxt,x
        tax
        lda px,x
        sta e8
        lda py,x
        sta e8+1
        clc
        #mid e0,e8,e4
        clc
        #mid e0+1,e8+1,e4+1
        #mid e0,e4,e2
        #mid e0+1,e4+1,e2+1
        #mid e4,e8,e6
        #mid e4+1,e8+1,e6+1
        #mid e0,e2,e1
        #mid e0+1,e2+1,e1+1
        #mid e2,e4,e3
        #mid e2+1,e4+1,e3+1
        #mid e4,e6,e5
        #mid e4+1,e6+1,e5+1
        #mid e6,e8,e7
        #mid e6+1,e8+1,e7+1
d1      #pix e1,e1+1
d2      #pix e2,e2+1
d3      #pix e3,e3+1
d4      #pix e4,e4+1
d5      #pix e5,e5+1
d6      #pix e6,e6+1
d7      #pix e7,e7+1
        ldx npt
        inx
        cpx lead0
        beq +
        jmp _e
+       rts
; first corner of each lead; next corner within a ring of ten
tens    .byte 0,10,20,30,40,50,60,70,80,90,100,110
nxt     .for i = 0, i < 120, i += 1
        .byte i % 10 == 9 ? i-9 : i+1
        .next

; stars: one dot for every corner
; all corners
stars   .block
        ldx #NP-1
-       ldy py,x
        lda ylo,y
        sta z
h       lda yhi,y
        sta z+1
        ldy px,x
        lda mask,y
        sta lm
        lda x8,y
        tay
        lda (z),y
        ora lm
        sta (z),y
        dex
        bpl -
        rts
        .endblock

; ring: the ten edges of the lead being rung, as full lines
; the lead being rung: ten lines
ring    ldx lead0
        lda #10
        sta e7
_l      stx e6
        lda px,x
        sta e0
        lda py,x
        sta e0+1
        lda nxt,x
        tax
        lda px,x
        sta e8
        lda py,x
        sta e8+1
        jsr fline
        ldx e6
        inx
        dec e7
        bne _l
        rts

; ball: moves from the previous corner to the current one in the first 16 frames of a row, in
; steps of a quarter (again by halving)
; the ball runs from the last corner to this one in the first two blows of a row
ball    ldx row
        lda px,x
        sta bx
        lda py,x
        sta by
        lda s8
        cmp #16
        bcs _x
        lsr a
        lsr a
        tay                     ; 0 to 3 quarters
        lda px-1,x
        sta t0
        lda py-1,x
        sta t1
        cpy #0
        beq _0
        cpy #2
        beq _2
        bcs _3
        jsr _h                  ; 1: middle, then halfway back
        lda bx
        sta m1x
        lda by
        sta m1y
        jmp _h
_2      jmp _h
_3      lda bx                  ; halfway between the middle and the end
        pha
        lda by
        pha
        jsr _h
        lda bx
        sta t0
        lda by
        sta t1
        pla
        sta by
        pla
        sta bx
        jmp _h
_0      lda t0
        sta bx
        lda t1
        sta by
_x      rts
_h      lda bx
        clc
        adc t0
        ror a
        sta bx
        lda by
        clc
        adc t1
        ror a
        sta by
        rts

; q_solid (interrupt): flip the banks when a picture is ready, move the ball sprite, draw the six
; bells in a column at the left (their height follows the rope paths)
; bells in a column at the left, the ball on its corner
q_solid lda ready
        beq +
        lda #0
        sta ready
        lda shown
        eor #1
        sta shown
        tax
        lda ddv,x
        sta vdd
        lda bx
        clc
        adc #12
        sta sx+6
        lda #0
        rol a
        sta bxm
        lda by
        clc
        adc #34
        sta sy+6
+       lda s8
        bne _nk
        lda trow
        jsr kindof
        sta kd
        asl a
        tax
        lda kpa,x
        ldy kpa+1,x
        ldx #0
-       sta pp,x
        pha
        tya
        sta pp+1,x
        pla
        clc
        adc #48
        bcc +
        iny
+       inx
        inx
        cpx #12
        bne -
_nk     ldx #5
_b      stx q0
        txa
        asl a
        tax
        lda (pp,x)
        inc pp,x
        bne +
        inc pp+1,x
; y = 44 + path * 3 / 4
+       sta q2                  ; y = 44 + path * 3 / 4
        lsr a
        lsr a
        sta q1
        lda q2
        sec
        sbc q1
        clc
        adc #44
        ldx q0
        sta sy,x
        lda cur,x
        tax
        ldy sw,x
        lda swing,y
        eor dir,x
        tay
        lda flash,x
        beq +
        lda #1
        bne _c
+       lda collt,x
_c      ldx q0
        sta sc,x
        tya
        sta sp,x
        lda belldx,y
        clc
        adc #40
        sta sx,x
        dex
        bpl _b
        lda #BOBP
        sta sp+6
        lda #1
        sta sc+6
        lda bxm
        beq +
        lda #$40
+       sta sxm
        lda #$7f
        sta sen
        sta smc
        rts
bxm     .byte 0
code3b
