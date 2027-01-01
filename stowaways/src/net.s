; ==== THE BRAIN (ca65): the two neural nets, forward pass and learning. Called from main.c. ====
; Net: 163 inputs -> 24 tanh units -> 1 output ("how much better does life get").
; Inputs: 0-8 senses (values 0..255), 9-47 held thing, 48-59 verb, 60-98 target thing, 99-162 hashed
; combination. Except for the 9 senses every input is 0 or 1 and only 4 are 1, so the pass is just
; adding 4 rows of weights: that is what makes it possible at 1 MHz.
; Memory per net: row i (24 words) at base + i*48, then 24 output weights at base+7824, then the bias.
; Fixed point: weights and sums are signed 16 bit with 4096 = 1.0.
; Value net on the 6502: 163 sparse inputs, 24 hidden (tanh), 1 output. Weights 16 bit, 4096 = 1.0. Learns by gradient steps
        .export _net_who, _net_base, _net_q, _net_learn, _rnd8, _nv, _nk, _nh, _dense, _qres, _verr, _w0, _w1
        .export _rs
        .exportzp _ri = ri
        .import tanh_, dtan_, sq1l, sq1h, sq2l, sq2h, rtab
        .importzp ptr1
HID     = 24
NB      = 9
NK      = 39
NV      = 12
W0      = $e000                 ; first mind
W1      = $b100                 ; second mind
OUTW    = 163*48                ; output weights behind the rows, then the bias
_w0     = W0
_w1     = W1

        ; s1l/s1h/s2l/s2h: pointers into the quarter square tables. Their LOW byte is the factor A.
        .segment "ZEROPAGE": zeropage
s1l:    .res 2                  ; pointers for products with one factor
s1h:    .res 2
s2l:    .res 2
s2h:    .res 2
r1:     .res 2
r2:     .res 2
r3:     .res 2
t0:     .res 1
t1:     .res 1
t2:     .res 1
t3:     .res 1
jj:     .res 1
ii:     .res 1
base:   .res 1                  ; high byte of the weights
ri:     .res 1
sgn:    .res 1
fac:    .res 1

        .segment "BSS"
_nv:    .res 1                  ; verb, kind, held
_nk:    .res 1
_nh:    .res 1
_dense: .res NB                 ; five needs, dark, rain, cold, near: 255 = 1.0
_qres:  .res 2
_verr:  .res 2                  ; wanted minus found
; bs = the part of the hidden sums that is the same for all options of one decision (senses + held)
bs:     .res 2*HID              ; sum of the inputs that stay the same
hv:     .res HID                ; |tanh|, 127 = 1.0
hs:     .res HID                ; sign
gl:     .res HID
gm:     .res HID
gh:     .res HID
rowv:   .res 1

        .segment "CODE"
; rnd8: next entry of the shuffled table XOR a seed. The seed is the operand of 'eor #' below
; (self modifying), bumped every time the table index wraps.
_rnd8:  ldx ri
        inc ri
        bne :+
        inc _rs+1
:       lda rtab,x
_rs:    eor #0                  ; changes itself
        ldx #0
        rts

; net_who(w): select Clod (0) or Moss (1): weight base page, and high bytes of the square tables
; A = 0 or 1
_net_who:
        tax
        lda whoh,x
        sta base
        lda #>sq1l
        sta s1l+1
        lda #>sq1h
        sta s1h+1
        lda #>sq2l
        sta s2l+1
        lda #>sq2h
        sta s2h+1
        rts
whoh:   .byte >W0, >W1

; factor(A): prepare multiplication by A. (s1l),y reads sq1l[A+y], (s2l),y reads sq2l[255-A+y],
; so A*y = ((A+y)^2 - (y-A)^2)/4 is (s1),y - (s2),y. No shifts, no loops.
; Factor A for the products
factor: sta s1l
        sta s1h
        eor #$ff
        sta s2l
        sta s2h
        rts

; row(X, A): zero page pointer X = address of input row A of the current net
; Pointer X (zero page) = row A
row:    tay
        lda rowl,y
        sta 0,x
        lda rowh,y
        clc
        adc base
        sta 1,x
        rts

; prod: signed weight times unsigned factor, result = product / 256 in t1:t0.
; First factor*low byte (only its high byte kept), then factor*high byte, added with carry. A negative
; weight was multiplied as unsigned, which is 256*A too big: the 'sbc s1l' (s1l holds A) repairs that.
; t1,t0 = factor * (r1),y word / 256, signed word. Y is at the low byte, stays
.macro  prod
        lda (r1),y
        sty jj
        tay
        lda (s1l),y
        sec
        sbc (s2l),y
        lda (s1h),y
        sbc (s2h),y
        sta t0                  ; low byte times factor, high part
        ldy jj
        iny
        lda (r1),y
        tay
        sta t2
        lda (s1l),y
        sec
        sbc (s2l),y
        sta t3
        lda (s1h),y
        sbc (s2h),y
        sta t1
        lda t3
        clc
        adc t0
        sta t0
        bcc :+
        inc t1
:       lda t2
        bpl :+
        lda t1
        sec
        sbc s1l
        sta t1
:
.endmacro

; net_base: bs = row(9+held) + sum over the 9 senses of sense * row. Done once per decision.
; Sum of needs, weather and what is held
_net_base:
        lda _nh
        clc
        adc #NB
        ldx #r1
        jsr row
        ldy #2*HID-1
:       lda (r1),y
        sta bs,y
        dey
        bpl :-
        lda #0
        sta ii
@in:    ldx ii
        lda _dense,x
        beq @no
        jsr factor
        lda ii
        ldx #r1
        jsr row
        ldy #0
@h:     prod
        ldy jj
        lda bs,y
        clc
        adc t0
        sta bs,y
        lda bs+1,y
        adc t1
        sta bs+1,y
        iny
        iny
        cpy #2*HID
        bcc @h
@no:    inc ii
        lda ii
        cmp #NB
        bcc @in
        rts

; rows: set r1/r2/r3 to the rows of verb, target and the hashed combination
; (held*3 + verb*17 + kind*7) AND 63, the same formula as brain.py on the PC
; Rows of verb, thing and their combination
rows:   lda _nv
        clc
        adc #NB+NK
        ldx #r1
        jsr row
        lda _nk
        clc
        adc #NB+NK+NV
        ldx #r2
        jsr row
        lda _nh                 ; held * 3 + verb * 17 + kind * 7, modulo 64
        asl a
        adc _nh
        sta t0
        lda _nv
        asl a
        asl a
        asl a
        asl a
        clc
        adc _nv
        adc t0
        sta t0
        lda _nk
        asl a
        asl a
        asl a
        sec
        sbc _nk
        clc
        adc t0
        and #63
        clc
        adc #NB+NK+NV+NK
        ldx #r3
        jmp row

; net_q: forward pass for one option. For each hidden unit: bs + r1 + r2 + r3, then tanh by table.
; Keeps |h| in hv and the sign in hs for a following net_learn. About 8300 cycles.
; Value of verb _nv with thing _nk. Result in _qres, hidden layer stays
_net_q: jsr rows
        ldy #0
        ldx #0
@h:     lda bs,y
        clc
        adc (r1),y
        sta t0
        iny
        lda bs,y
        adc (r1),y
        sta t1
        dey
        lda t0
        clc
        adc (r2),y
        sta t0
        iny
        lda t1
        adc (r2),y
        sta t1
        dey
        lda t0
        clc
        adc (r3),y
        sta t0
        iny
        lda t1
        adc (r3),y
        iny
        ; table covers -4..+4: if the high byte is outside $c0..$3f the result saturates to index 255 or 0
        cmp #$40                ; beyond 4: flat
        bcs @big
; index = sum/128 + 128 (asl/rol takes one bit more out of the low byte, eor #$80 adds 128)
@fit:   asl t0
        rol a
        eor #$80
@look:  sty jj
        tay
        lda tanh_,y
        sta hv,x
        lda #0
        cpy #$80
        bcs :+
        lda #$ff
:       sta hs,x
        ldy jj
        inx
        cpx #HID
        bcc @h
        bcs @out
@big:   cmp #$80
        bcs @neg
        lda #$ff
        bne @look
@neg:   cmp #$c0
        bcs @fit
        lda #0
        beq @look
; output: q = sum over hidden of output weight * h, plus bias. Sign of h chooses add or subtract.
@out:   lda #<OUTW
        sta r1
        lda #>OUTW
        clc
        adc base
        sta r1+1
        lda #0
        sta t2+0
        sta _qres
        sta _qres+1
        sta ii
@o:     ldx ii
        lda hv,x
        beq @z
        jsr factor
        txa
        asl a
        tay
        prod
        ldx ii
        lda hs,x
        bne @minus
        lda _qres
        clc
        adc t0
        sta _qres
        lda _qres+1
        adc t1
        sta _qres+1
        jmp @z
@minus: lda _qres
        sec
        sbc t0
        sta _qres
        lda _qres+1
        sbc t1
        sta _qres+1
@z:     inc ii
        lda ii
        cmp #HID
        bcc @o
        ; x2 because h is scaled 127 = 1.0 and prod divided by 256
        asl _qres
        rol _qres+1
        ldy #2*HID              ; bias
        lda _qres
        clc
        adc (r1),y
        sta _qres
        iny
        lda _qres+1
        adc (r1),y
        sta _qres+1
        rts

; net_learn: one gradient step (TD learning: main.c puts "target - q" in _verr). About 45000 cycles.
; Step towards _verr (4096 = 1.0, cut at 1.0). The hidden layer belongs to the last _net_q
_net_learn:
        lda #0
        sta sgn
        ; take the sign out of the error, then squeeze |error| to 7 bits (127 = 1.0, saturating)
        lda _verr+1
        bpl :+
        dec sgn
        lda #0
        sec
        sbc _verr
        sta _verr
        lda #0
        sbc _verr+1
        sta _verr+1
:       ldx #3                  ; to 7 bits
@s:     asl _verr
        rol _verr+1
        bcs @cut
        bmi @cut
        dex
        bne @s
        lda _verr+1
        jmp :+
@cut:   lda #127
:       sta fac
        bne :+
        rts
:       lda #<OUTW
        sta r1
        lda #>OUTW
        clc
        adc base
        sta r1+1
        lda #0
        sta ii
; STEP 1, per hidden unit j: blame = output weight * (1 - h^2), then times the error. Stored as a
; 24 bit signed number gh:gm:gl, far finer than the 16 bit weights.
@j:     ldx ii                  ; what each hidden cell is to blame for
        ldy hv,x
        lda dtan_,y
        jsr factor
        txa
        asl a
        tay
        prod                    ; o * (1 - h * h)
        lda t1
        sta rowv                ; sign
        bpl :+
        lda #0
        sec
        sbc t0
        sta t0
        lda #0
        sbc t1
        sta t1
:       lda fac
        jsr factor
        ldy t0
        lda (s1l),y
        sec
        sbc (s2l),y
        sta t2
        lda (s1h),y
        sbc (s2h),y
        sta t3
        ldy t1
        lda (s1l),y
        sec
        sbc (s2l),y
        sta t0
        lda (s1h),y
        sbc (s2h),y
        tay
        lda t0
        clc
        adc t3
        sta t3
        tya
        adc #0
        ; >>3, and cap the result if it does not fit
        ldx #3
:       lsr a
        ror t3
        ror t2
        dex
        bne :-
        cmp #0
        beq :+
        lda #$ff                ; too much: hold on
        sta t3
:       lda #0
        sta t1
        ldx ii
        lda rowv
        eor sgn
        bmi @m
        lda t2
        sta gl,x
        lda t3
        sta gm,x
        lda t1
        sta gh,x
        jmp @ow
@m:     lda #0
        sec
        sbc t2
        sta gl,x
        lda #0
        sbc t3
        sta gm,x
        lda #0
        sbc t1
        sta gh,x
; STEP 2, output weight: w += error*h/64. STOCHASTIC ROUNDING: the low byte of the step is added to
; a random byte, and only the carry goes into the weight. A step of 0.3 units is then applied 30% of
; the time, so tiny lessons are not lost to truncation.
@ow:    ldy hv,x                ; output weight: error * h / 64
        lda (s1l),y
        sec
        sbc (s2l),y
        sta t2
        lda (s1h),y
        sbc (s2h),y
        asl t2
        rol a
        asl t2
        rol a
        sta t3
        ldy ri
        inc ri
        lda rtab,y
        clc
        adc t2
        lda ii
        php
        asl a
        tay
        plp
        lda hs,x
        eor sgn
        bmi @om
        lda (r1),y
        adc t3
        sta (r1),y
        iny
        lda (r1),y
        adc #0
        sta (r1),y
        jmp @oe
@om:    lda t3                  ; carry = one more
        adc #0
        sta t3
        lda (r1),y
        sec
        sbc t3
        sta (r1),y
        iny
        lda (r1),y
        sbc #0
        sta (r1),y
@oe:    inc ii
        lda ii
        cmp #HID
        bcs :+
        jmp @j
; bias += error/16
:       ldy #2*HID              ; bias: error / 16
        lda fac
        asl a
        bit sgn
        bmi :+
        clc
        adc (r1),y
        sta (r1),y
        iny
        lda (r1),y
        adc #0
        sta (r1),y
        jmp @rows
:       sta t0
        lda (r1),y
        sec
        sbc t0
        sta (r1),y
        iny
        lda (r1),y
        sbc #0
        sta (r1),y
; STEP 3: the four one-hot inputs that were on get the whole gradient added to their rows
@rows:  jsr rows                ; four rows that were on
        jsr onehot
        lda r2
        ldx r2+1
        jsr setr
        jsr onehot
        lda r3
        ldx r3+1
        jsr setr
        jsr onehot
        lda _nh
        clc
        adc #NB
        ldx #r1
        jsr row
        jsr onehot
        lda #0
        sta rowv
; STEP 4: the nine sense rows get gradient * sense value (skipped when the sense is 0)
@d:     ldx rowv                ; and the ones in between
        lda _dense,x
        beq @n
        jsr factor
        lda rowv
        ldx #r1
        jsr row
        lda #0
        sta ii
@c:     ldx ii                  ; gradient * input
        ldy gl,x
        lda (s1h),y
        sec
        sbc (s2h),y
        sta t0
        ldy gm,x
        lda (s1l),y
        sec
        sbc (s2l),y
        sta t2
        lda (s1h),y
        sbc (s2h),y
        sta t1
        lda t2
        clc
        adc t0
        sta t0
        bcc :+
        inc t1
; gh is the sign extension: correct the high byte for a negative gradient
:       lda gh,x                ; 0 or 255
        beq :+
        lda t1
        sec
        sbc s1l
        sta t1
        lda #$ff
:       sta t2
        txa
        asl a
        tay
        ldx ri
        inc ri
        lda rtab,x
        clc
        adc t0
        lda (r1),y
        adc t1
        sta (r1),y
        iny
        lda (r1),y
        adc t2
        sta (r1),y
        inc ii
        lda ii
        cmp #HID
        bcc @c
@n:     inc rowv
        lda rowv
        cmp #NB
        bcc @d
        rts
setr:   sta r1
        stx r1+1
        rts
; onehot: row r1 += gradient/256 with the same stochastic rounding, 24 weights
onehot: ldy #0
        ldx #0
@c:     stx ii
        ldx ri
        inc ri
        lda rtab,x
        ldx ii
        clc
        adc gl,x
        lda (r1),y
        adc gm,x
        sta (r1),y
        iny
        lda (r1),y
        adc gh,x
        sta (r1),y
        iny
        inx
        cpx #HID
        bcc @c
        rts

        ; row addresses: input i * 48 bytes, split in low and high byte tables (no multiply at run time)
        .segment "RODATA"
rowl:   .repeat 163, i
        .byte <(i*48)
        .endrepeat
rowh:   .repeat 163, i
        .byte >(i*48)
        .endrepeat
