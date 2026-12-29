; NOTE: the ray caster. Included by main.asm at $1000 (and by t_ray.asm).
; Called: target (which screen to draw into), then render (one picture, 40 x 19 cells).
;
; World: a grid of 256 x 256 cells = the 64 KB address space. Cell (x, y) is the byte
; at address y*256 + x, x = low byte = east, y = high byte = south. A tower stands in
; the first half (0..0.5) of its cell in both directions, the rest is street. Its
; height is the value of the byte; 0 = no tower.
;
; Method: one ray per screen column, a 2D march over the grid from near to far. Each
; step moves one cell along the MAJOR axis (the one the ray runs mostly along). A ray
; can hit the FRONT face (at a grid plane of the major axis) or a SIDE face (between
; two planes). Because hits arrive near to far, each tower only draws what is above
; everything drawn before (yb), so nothing is painted twice.
; No division and almost no multiplication per step: distance and height go through
; logarithm and exponent tables.
;
; Cell byte in extended colour mode: bits 6-7 = background register ($d021..$d024),
; bits 0-5 = character. Characters 1..8 partial blocks (roof line), 16..31 big
; windows, 32..47 small windows, 48 street.
; The eye. 40 rays through memory: low byte of the address = east, high byte = south, value = height
; NROW = character rows used by the 3D view
NROW    = 19
; FARR = default view distance in cells (the palette overrides farr)
FARR    = 13
; Zero page. cax/cay = camera position 8.8 (low = fraction, high = cell),
; cang = heading (256 = full turn), camh = eye height (same unit as byte values),
; hz = screen line of the horizon.
; col = ray, rx/ry = ray direction (16 bit), sl = minor step per major step (.8),
; tl/th = distance to the current grid plane, dl/dh = distance per plane,
; yb = lowest screen line not yet covered, vmax = lowest height still visible,
; prow/pcr = row and character of the last roof line, pp = its screen row address,
; tgt = address of the tower hit by the middle column (status line, fire button).
p       = $12
cax     = $02
cay     = $04
cang    = $06
camh    = $07
hz      = $08
col     = $09
rx      = $0a
ry      = $0c
stx_    = $0e
sty_    = $10
bf      = $14
bl      = $15
sl      = $16
slh     = $17
tl      = $18
th      = $19
dl      = $1a
dh      = $1b
d2      = $1c
kk      = $1d
cnt     = $1e
yb      = $1f
ul      = $20
uh      = $21
val     = $22
lt      = $23
vmax    = $24
pp      = $25
prow    = $27
pcr     = $28
mlo     = $29
fch     = $2a
fend    = $2b
yy      = $2c
sd      = $2d
wxp     = $2e
wxn     = $2f
wyp     = $30
wyn     = $31
rxp     = $32
rxn     = $33
ryp     = $34
ryn     = $35
lch     = $36
hzr     = $37
base    = $38
tm_     = $39
clb     = $3a
ax_     = $3b
ay_     = $3c
sxl     = $3d
syl     = $3e
al      = $3f
tyl     = $40
tyh     = $41
tset    = $42
tgt     = $43
farr    = $45

; A * X -> high byte in A, low byte in mlo, by quarter squares:
;   a*x = (a+x)^2/4 - (a-x)^2/4.
; A is patched into the LOW byte of four table addresses (self-modifying), X indexes.
; sq holds n*n/4, nq holds (n-255)^2/4; A eor $ff makes the second one (x-a).
; The tables must be page aligned.
mul     .macro          ; A * X, high byte in A, low in mlo
        sta _1+1
        sta _3+1
        eor #$ff
        sta _2+1
        sta _4+1
        sec
_1      lda sqlo,x
_2      sbc nqlo,x
        sta mlo
_3      lda sqhi,x
_4      sbc nqhi,x
        .endm

; Per picture setup: distance to the first grid plane in each of the four
; directions (wxp/wxn/wyp/wyn) and the cell it belongs to (rxp/rxn/ryp/ryn).
; One picture into the hidden screen
render  lda #0
        sta p
        lda cax         ; distance to the first line of towers, all four directions
        eor #$ff
        clc
        adc #1
        sta wxp
        lda cax
        cmp #1
        lda cax+1
        adc #0
        sta rxp
        lda cax
        sec
        sbc #$80                ; the far face of a tower is at fraction $80
        sta wxn
        lda cax+1
        sbc #0
        sta rxn
        lda cay
        eor #$ff
        clc
        adc #1
        sta wyp
        lda cay
        cmp #1
        lda cay+1
        adc #0
        sta ryp
        lda cay
        sec
        sbc #$80
        sta wyn
        lda cay+1
        sbc #0
        sta ryn
        ; lch = log of eye height, used to find the foot of every tower
        ldx camh
        lda lg,x
        sta lch
        lda hz
        lsr a
        lsr a
        lsr a
        sta hzr
        ; Ray direction of the leftmost column (r0) and step per column (st), from the
        ; heading. y uses heading - 64 (a quarter turn).
        ldx cang
        lda stlo,x
        sta stx_
        lda sthi,x
        sta stx_+1
        lda r0lo,x
        sta rx
        lda r0hi,x
        sta rx+1
        txa
        sec
        sbc #64
        tax
        lda stlo,x
        sta sty_
        lda sthi,x
        sta sty_+1
        lda r0lo,x
        sta ry
        lda r0hi,x
        sta ry+1
        ldx #0
        stx col
        stx tset
; One column. Even columns show the low nibble of a byte, odd columns the high
; nibble: self-modify the high byte of the table address at hit._nib (niba/nibb).
raylp   lda #>niba      ; even columns low half of the byte, odd columns high half
        sta hit._nib+2
        lda col
        lsr a
        bcc +
        inc hit._nib+2
+       clc
        lda rx
        ; ax_/ay_ = size of the direction components (one's complement if negative).
        adc stx_
        sta rx
        lda rx+1
        adc stx_+1
        sta rx+1
        bpl +
        eor #$ff
+       sta ax_
        clc
        lda ry
        adc sty_
        sta ry
        lda ry+1
        adc sty_+1
        sta ry+1
        bpl +
        eor #$ff
+       sta ay_
        ; nothing covered yet: bottom line 152, no roof line, any non zero height visible
        lda #NROW*8
        sta yb
        lda #255
        sta prow
        lda #1
        sta vmax
        lda farr
        sta cnt
        ; Pick the major axis, load distance per plane, compute the slope, jump to one of
        ; 8 copies of the march loop (no sign tests inside the loop).
        ldx ay_
        cpx ax_
        bcc xmaj
        lda dtlo,x
        sta dl
        lda dthi,x
        sta dh
        lda dth2,x
        sta d2
        lda rc7,x
        ldx ax_
        jsr slope
        bit ry+1
        bmi _n
        bit rx+1
        bmi +
        jmp mypp
+       jmp mypn
_n      bit rx+1
        bmi +
        jmp mynp
+       jmp mynn
xmaj    ldx ax_
        lda dtlo,x
        sta dl
        lda dthi,x
        sta dh
        lda dth2,x
        sta d2
        lda rc7,x
        ldx ay_
        jsr slope
        bit rx+1
        bmi _n
        bit ry+1
        bmi +
        jmp mxpp
+       jmp mxpn
_n      bit ry+1
        bmi +
        jmp mxnp
+       jmp mxnn

; sl = minor / major as .8 fraction (rc7 = 16384/major, result / 64), 1..255.
; kk = log(dt / sl): turns a distance along the MINOR axis into ray distance.
slope   #mul
        sta tm_         ; product / 64
        lda mlo
        asl a
        rol tm_
        bcs _m
        asl a
        rol tm_
        bcc +
_m      lda #255
        sta tm_
+       lda tm_
        bne +
        lda #1
        sta tm_
+       lda tm_
        sta sl
        lsr a
        sta slh
        tax
        ldy d2
        lda lg,y
        sec
        sbc lg,x
        bcs +
        lda #0
+       sta kk
        rts

; March loop, generated 8 times. maj: 1 = major axis is y. sa/sb = direction signs
; of the major and minor axis. Inside: ca = major coordinate, cb = minor.
; march major axis, direction, minor direction
march   .macro maj, sa, sb
        .if \maj == 1
ca      = cay
cb      = cax
wp      = wyp
wn      = wyn
rp      = ryp
rn      = ryn
        .else
ca      = cax
cb      = cay
wp      = wxp
wn      = wxn
rp      = rxp
rn      = rxn
        .endif
        ; First the special case: I stand inside a row of towers (major fraction < .5)
        ; and in a minor street. The ray may hit the side of the neighbour before the
        ; first grid plane.
        lda ca          ; towers beside me, in my own row
        bmi _far
        ldx cb
        bpl _far
        .if \sa > 0
        eor #$7f
        .endif
        ldx sl
        #mul
        sta tm_
        lda cb
        .if \sb > 0
        clc
        adc tm_
        bcc _far
        .else
        sec
        sbc tm_
        bmi _far
        .endif
        .if \maj == 1
        lda ca+1
        sta p+1
        ldy cb+1
        .if \sb > 0
        iny
        .endif
        .else
        lda cb+1
        .if \sb > 0
        clc
        adc #1
        .endif
        sta p+1
        ldy ca+1
        .endif
        lda (p),y               ; height = the byte itself, read from the live memory
        beq _far
        sta val
        lda p+1
        sta tyh
        lda #0
        sta tl
        sta th
        .if \sb > 0
        sec
        sbc cb
        .else
        lda cb
        and #127
        .endif
        jsr side
; Distance to the first plane: t = w * dt, and minor position there: cb +/- w*sl.
_far    .if \sa > 0
        lda wp
        .else
        lda wn
        .endif
        sta tm_+0
        ldx d2          ; t = 2 * w * dt/2
        #mul
        asl mlo
        rol a
        sta tl
        lda #0
        rol a
        sta th
        lda tm_
        ldx sl
        #mul
        .if \sb > 0
        clc
        adc cb
        sta bf
        lda cb+1
        adc #0
        .else
        sta tm_
        lda cb
        sec
        sbc tm_
        sta bf
        lda cb+1
        sbc #0
        .endif
        .if \maj == 1
        sta bl
        .else
        sta p+1
        .endif
        .if \sa > 0
        lda rp
        .else
        lda rn
        .endif
        .if \maj == 1
        sta p+1
        .else
        sta al
        .endif
; One grid plane per loop. bf = minor fraction: < $80 means the ray is inside a
; tower footprint at this plane (front hit), else in the street (_gap).
_row    lda bf
        bmi _gap
        .if \maj == 1
        ldy bl
        .else
        ldy al
        .endif
        lda (p),y
        cmp vmax                ; lower than the last tower above eye height: cannot be seen
        bcc _nx
        sta val
        jsr front
        lda yb
        beq _end
; Step to the next plane: minor += sl, distance += dt, major cell +/- 1.
_nx     lda bf
        .if \sb > 0
        clc
        adc sl
        sta bf
        bcc +
        .if \maj == 1
        inc bl
        .else
        inc p+1
        .endif
+
        .else
        sec
        sbc sl
        sta bf
        bcs +
        .if \maj == 1
        dec bl
        .else
        dec p+1
        .endif
+
        .endif
        clc
        lda tl
        adc dl
        sta tl
        lda th
        adc dh
        sta th
        .if \maj == 1
        .if \sa > 0
        inc p+1
        .else
        dec p+1
        .endif
        .else
        .if \sa > 0
        inc al
        .else
        dec al
        .endif
        .endif
        dec cnt
        bne _row
_end    jmp raydone
; In the street at this plane: does the ray cross into a tower within the next
; half cell (slh)? Then it hits that tower's side face.
_gap    .if \sb > 0
        clc
        adc slh
        bcc _nx
        .if \maj == 1
        ldy bl
        iny
        ldx p+1
        stx tyh
        lda (p),y
        .else
        ldy al
        inc p+1
        ldx p+1
        stx tyh
        lda (p),y
        dec p+1
        .endif
        cmp vmax
        bcc _nx
        sta val
        lda #0
        sec
        sbc bf
        .else
        sec
        sbc slh
        bmi _nx
        ldx p+1
        stx tyh
        .if \maj == 1
        ldy bl
        .else
        ldy al
        .endif
        lda (p),y
        cmp vmax
        bcc _nx
        sta val
        lda bf
        and #127
        .endif
        jsr side
        lda yb
        bne _nx
        jmp raydone
        .endm

mypp    #march 1,1,1
mypn    #march 1,1,-1
mynp    #march 1,-1,1
mynn    #march 1,-1,-1
mxpp    #march 0,1,1
mxpn    #march 0,1,-1
mxnp    #march 0,-1,1
mxnn    #march 0,-1,-1

; Side hit: A = distance along the minor axis from here to the face. Distance =
; tl/th + ex[lg[A] + kk]. sd = class $80 (side colour, $d023).
; Side of a tower, A = how far along the minor axis: t between two lines
side    sty tyl
        tax
        lda lg,x
        clc
        adc kk
        bcc +
        lda #255
+       tax
        lda ex,x
        clc
        adc tl
        sta ul
        lda th
        adc #0
        sta uh
        lda #$80
        sta sd
        jmp hit
front   sty tyl                 ; front hit: distance is the plane distance, class $c0 ($d024)
        ldx p+1
        stx tyh
        lda tl
        sta ul
        lda th
        sta uh
        lda #$c0
        sta sd
; Draw one tower. val = height, ul/uh = distance.
; Step 1: lt = 32*log2(distance) - 128. Three ranges so that an 8 bit table index
; keeps enough precision (distance, distance/4, distance/16).
; Tower of height val at distance ul/uh
hit     .block
        lda uh
        beq _t0
        cmp #4
        bcs _t2
        tax
        ldy ul
        lda sl6,x
        ora sr2,y
        tax
        lda lgb,x
        jmp _t
_t0     ldx ul
        lda lga,x
        jmp _t
_t2     tax
        ldy ul
        lda sl4,x
        ora sr4,y
        tax
        lda lg,x
_t      sta lt
        ; Step 2: screen line of the roof: hz -/+ ex[lg[|val - eye|] - lt + KLOG], that is
        ; a perspective division done with logarithms. Clip to the screen.
        lda val
        sec
        sbc camh
        bcc _below
        tax
        lda lg,x        ; higher than my eye
        sec
        sbc lt
        bcs +
        adc #KLOG
        bcs _q
        lda #0
        beq _o
+       adc #KLOG-1
        bcs _top
_q      tax
        lda ex,x
_o      sta tm_
        lda hz
        sec
        sbc tm_
        bcs +
_top    lda #0
+       cmp yb
        bcs _rts                ; roof not above what is already there: hidden
        sta yy
        ; A tower higher than the eye hides every farther tower that is not higher.
        ldx val
        inx
        bne +
        dex
+       stx vmax
        ; remember the first visible hit of the middle column for the status line
        lda col
        cmp #20
        bne _vis
        lda tset
        bne _vis
        inc tset
        lda tyl
        sta tgt
        lda tyh
        sta tgt+1
        jmp _vis
_rts    rts
; Roof below eye height.
_below  eor #$ff
        adc #1
        tax
        lda lg,x
        sec
        sbc lt
        bcs +
        adc #KLOG
        bcs _q2
        lda #0
        beq _o2
+       adc #KLOG-1
        bcs _rts
_q2     tax
        lda ex,x
_o2     clc
        adc hz
        bcs _rts
        cmp yb
        bcs _rts
        sta yy
; Step 3: the street between the previous tower and this one. Its far edge is the
; foot of this tower: hz + ex[lg[eye] - lt + KLOG], rounded down to a cell edge.
_vis    lda yb          ; street in front of it
        cmp hz
        bcc _nog
        beq _nog
        lda lch
        sec
        sbc lt
        bcs +
        adc #KLOG
        bcs _q3
        lda #0
        beq _o3
+       adc #KLOG-1
        bcs _nog
_q3     tax
        lda ex,x
_o3     clc
        adc hz
        bcs _nog
        adc #7
        bcs _nog
        and #$f8
        cmp yb
        bcs _nog
        sta base
        lsr a
        lsr a
        lsr a
        tay
        ldx yb
        dex
        txa
        lsr a
        lsr a
        lsr a
        tax
        lda #48
        jsr fill
        lda base
        sta yb
        cmp yy
        beq _rts
        bcc _rts
; Step 4: class and window size by distance: near big windows (16..31), from
; distance high byte 5 small ones (32..47), from 7 the far colour ($d022).
_nog    lda sd          ; colour class and window size
        ldx uh
        cpx #5
        bcc +
        cpx #7
        bcs _fa
        ora #32
        bne _cl
_fa     lda #$40+32
        bne _cl
+       ora #16
_cl     sta clb
        ; The roof line cell of the nearer tower gets this tower's colour as background:
        ; what shows above a roof is whatever stands behind it.
        and #$c0
        ldx prow        ; what is behind the last roof line
        bmi +
        ora pcr
        ldy col
        sta (pp),y
; window pattern = one nibble of the byte: the windows are its bits
+       ldx val
_nib    lda niba,x
        and #15
        ora clb
        sta fch
        ; Fill from the cell under the roof to the previous bottom with the window char,
        ; then write the partial block for the roof itself.
        lda yy
        lsr a
        lsr a
        lsr a
        sta prow
        tay
        ldx yb
        dex
        txa
        lsr a
        lsr a
        lsr a
        tax
        lda yy
        beq _full
        cpx prow
        beq _cr
        iny
        lda fch
        jsr fill
_cr     ldy prow        ; roof line
        lda rowlo,y
        sta pp
        lda rowhi,y
_rhp    ora #0                  ; patched by target: screen page
        sta pp+1
        lda yy
        eor #7
        and #7
        clc
        adc #1
        sta pcr                 ; glyph 1..8: that many lines filled from the bottom
        ldy col
        sta (pp),y
        lda prow
        asl a
        asl a
        asl a
        sta yb
        rts
_full   lda fch
        jsr fill
        lda #0
        sta yb
        lda #255
        sta prow
        rts
        .bend

raydone lda yb                  ; Ray finished: street up to the horizon if needed, sky (char 0) above that.
        beq _nx
        ldx yb
        dex
        txa
        lsr a
        lsr a
        lsr a
        tax
        cmp hzr
        bcc _sky
        beq _sky
        lda hzr         ; street up to the horizon
        tay
        iny
        lda #48
        jsr fill
        ldx hzr
_sky    ldy #0
        tya
        jsr fill
_nx     inc col
        lda col
        cmp #40
        beq +
        jmp raylp
+       rts

; fill(A = char, X = bottom row, Y = top row) in column col.
; Speed code: fblk is 19 "sta screen_row,x" instructions, bottom row first. Jump in
; at the bottom row, temporarily put an RTS ($60) behind the top row, restore the
; STA opcode ($9d) after. No loop counter.
; Column col, rows X up to Y with char A
fill    sta fch
        lda ent,x
fl1     sta fl2+1
        ldx ent1,y
        lda #$60
fl3     sta fblka,x
        stx fend
        ldx col
        lda fch
fl2     jsr fblka
        ldx fend
        lda #$9d
fl4     sta fblka,x
        rts
ent     .byte range(NROW)*-3+(NROW-1)*3  ; entry offset for bottom row (3 bytes per instruction)
ent1    .byte range(NROW)*-3+NROW*3  ; offset just behind the top row
rowlo   .byte <(range(NROW)*40)
rowhi   .byte >(range(NROW)*40)
; Point the drawing code at screen A (page number): patches three jumps/stores to
; fblka or fblkb and the row address page.
; Draw into screen A (page in A)
target  sta hit._rhp+1
        ldx #>fblka
        cmp #>SCRA
        beq +
        ldx #>fblkb
+       stx fl3+2
        stx fl2+2
        stx fl4+2
        rts
        ; Page aligned so that only the low byte of the JSR operand has to be patched.
        .align 256
fblka   .for r := NROW-1, r >= 0, r -= 1
        sta SCRA+40*r,x
        .next
        rts
        .align 256
fblkb   .for r := NROW-1, r >= 0, r -= 1
        sta SCRB+40*r,x
        .next
        rts
