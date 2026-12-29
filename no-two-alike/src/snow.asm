; ============================================================================
; no-two-alike/snow.asm : the crystal, a cellular automaton on a hex grid
; (C. A. Reiter's model, 2005), in 8 bit and in place. ref.c does exactly the
; same in C; t_snow.py compares them after every step.
;
; Coordinates: hex cell (q, r), only the wedge 0 <= r <= q is stored (1/12 of
; the flake). Row r, column x = q - r. Ring = q + r. Address of a cell in
; each of the four arrays: base + r*64 + 4 + x. The 4 spare bytes on the left
; take mirrored "ghost" cells, so the inner loop has no edge tests.
;
; Six neighbours of (x, r):
;   same row    x-1, x+1
;   row r+1     x-1, x-2
;   row r-1     x+1, x+2
;
; Rules per step:
;   air cell not touching ice: u = u/2 + (sum of 6 neighbours)/12
;   air cell touching ice ("boundary", T=1): it holds its water in SH:SL and
;     adds (sum)/12 + gamma; when that 16 bit value overflows it freezes.
;   ice (T=2): nothing.
; beta = vapour far away, gamma = extra water a boundary cell gets.
; ============================================================================
; Snow crystal, 1/12 of it: row r, column x = q - r. 1.0 = 256. Every cell trades vapour with its six neighbours, a wet cell at the ice keeps it and freezes at 1.0
; Reference: ref.c. Needs U, T, SL, SH (7 pages each, page aligned)
RR = 47                                 ; last row that can exist; largest ring is 47
; Zero page ($20-$38). main.asm clears it at boot.
wmax = $20                              ; ring up to which cells are computed
tip = $21                               ; largest ring that has ice
beta = $22                              ; background vapour
glo = $23                               ; gamma, 16 bit
ghi = $24
margin = $25                            ; wmax is kept at tip + margin
tp = $26
tq = $27
xs = $28
fr = $29
fx = $2a
fq = $2b
nq = $2c                                ; q, r of the neighbour being woken
nr = $2d
ptu = $2e                               ; pointers to U, T, SL, SH
ptt = $30
ptl = $32
pth = $34
qin = $36                               ; write index of the freeze queue
kind = $37
dirn = $38
at .function r, x                       ; address offset of cell (row r, column x)
        .endf r*64+4+x

; pairs: the neighbours of cell X (register) in row r are added in three pairs
; and each sum is halved: A = (a + b + carry) / 2 with "ror". The bit that
; falls out stays in the carry and is added to the next pair, so rounding
; errors do not pile up. Result: tp = same row, tq = row above, A = row below.
; Neighbours of cell x in three pairs, the bit that ror drops goes into the next pair
pairs .macro r
        lda U+at(\r,1),x
        adc U+at(\r,-1),x
        ror a
        sta tp
        lda U+at(\r+1,-1),x
        adc U+at(\r+1,-2),x
        ror a
        sta tq
        .if \r                          ; below row 0 is the mirror image of row 1
        lda U+at(\r-1,1),x
        adc U+at(\r-1,2),x
        .else
        lda U+at(1,-2),x
        adc U+at(1,-1),x
        .endif
        ror a
        .endm

; line r: update row r from column wmax-2r down to 0. One copy per row is
; unrolled by .for, so all addresses are absolute,X (4 cycles).
line .macro r
        lda wmax
        sec
        sbc #2*\r                       ; cells of this row inside ring wmax: x = 0 .. wmax-2r
        bcs +
        rts                             ; nothing left: the higher rows are empty too, leave sstep
+       tax
; Mirror cells across the diagonal q = r, and the cell x = -1 of row r+1.
        .if \r
        lda U+at(\r-1,1)        ; mirror at the diagonal
        sta U+at(\r,-1)
        lda U+at(\r-1,2)
        sta U+at(\r+1,-2)
        .endif
        lda U+at(\r,1)
        sta U+at(\r+1,-1)
        clc
_cell   ldy T+at(\r,0),x                ; T: 0 = air
        bne _ice
        #pairs \r
        tay                             ; A = third pair sum
        lda U+at(\r,0),x
        lsr a                           ; u/2, the lost bit goes back in through carry
; + (pair sums)/6 = sum of six/12. Three tables with rounding offsets 4, 0, 2
; so that the three truncations average out.
        adc d6c,y
        ldy tp
        adc d6a,y
        ldy tq
        adc d6b,y
        sta U+at(\r,0),x
_next   dex
        bpl _cell
        jmp _end
_ice    dey                             ; T-1 = 0: boundary cell
        bne _next
        #pairs \r
        adc tp                          ; boundary: all three pair sums = half the sum of six ...
        bcs +
        adc tq
        bcc _ok
+       lda #255                        ; ... clipped to 255
_ok     tay
; water += t/6 (= sum/12, 8.8 fixed point) + gamma, via table tgl/tgh
        clc
        lda SL+at(\r,0),x
        adc tgl,y
        sta SL+at(\r,0),x
        lda SH+at(\r,0),x
        adc tgh,y
        sta SH+at(\r,0),x
        bcc _next                       ; no overflow: below 1.0 (65536), stays water
        stx xs
        lda #\r
        jsr freeze                      ; A = row, X = column: freeze it
        ldx xs
        clc
        jmp _next
_end
        .endm

; sstep: one step of the automaton. First widen the computed area until it is
; margin rings beyond the tips (new ring = vapour beta), then all 24 rows.
; One step. Set beta, glo, ghi with setair
sstep   lda wmax
        cmp #RR
        bcs _go
        lda tip
        clc
        adc margin
        cmp wmax
        bcc _go
        beq _go
        inc wmax
        jsr border
        jmp sstep
_go
        .for r in range(RR/2+1)         ; unrolled: rows 0..23
        #line r
        .next
        rts

; border: set the cells of ring wmax+1 to beta (one per row, x = wmax+1-2r).
; Vapour at the edge = beta
border  lda wmax
        clc
        adc #<U+at(0,1)
        sta ptu
        lda #>U
        sta ptu+1
        ldy #0
        ldx wmax
        inx
_l      lda beta
        sta (ptu),y
        lda ptu
        clc
        adc #62                         ; next row, two columns less: +64 - 2
        sta ptu
        bcc +
        inc ptu+1
+       dex
        bmi +
        dex
        bpl _l
+       rts

; setair(A = beta, X/Y = gamma low/high): build tg[t] = t*256/6 + gamma for
; all t, so a boundary cell needs one indexed add per byte.
; A = vapour in the air, X, Y = low, high of what a wet cell gets for nothing
setair  sta beta
        stx glo
        sty ghi
        ldx #0
-       lda t6l,x
        clc
        adc glo
        sta tgl,x
        lda t6h,x
        adc ghi
        sta tgh,x
        inx
        bne -
        jmp border

; sstart: fill U with beta, clear T, freeze the centre cell.
; New crystal: everything vapour, one cell of ice. After setair and margin
sstart  ldx #0
        stx qin
        lda beta                        ; (A = beta for the U fill)
-       .for p in range(7)
        sta U+p*256,x
        .next
        inx
        bne -
        txa                             ; A = 0 for the T fill
-       .for p in range(7)
        sta T+p*256,x
        .next
        inx
        bne -
        lda margin
        sta wmax
        lda #0
        sta tip
        tax
        jsr freeze                      ; X = 0, A = 0: row 0, column 0
        jmp border

; freeze(A = row r, X = column x): T = 2, U = 0, queue it for drawing, update
; tip, then turn every air neighbour into a boundary cell: its vapour becomes
; its collected water (SH = U, SL = 0, U = 0).
; Freeze the cell at row A, column X, wake its neighbours
freeze  sta fr
        stx fx
        txa
        clc
        adc fr
        sta fq                          ; q = x + r
        ldx fr
        lda fx
        jsr where
        lda #2
        sta (ptt),y                     ; T = ice
        tya
        sta (ptu),y                     ; Y = 0: vapour of an ice cell is 0
        ldx qin
        lda fq
        sta quq,x
        clc
        adc fr                          ; ring of this cell
        cmp tip
        bcc +
        sta tip
+       lda fr
        sta qur,x
        lda kind
        sta quk,x
        inc qin
; Six neighbours; folded back into the wedge if they fall outside it.
        ldx #5
_dir    stx dirn
        lda fq
        clc
        adc dq,x
        sta nq
        lda fr
        clc
        adc dr,x
        bpl +
        dec nq                  ; below the axis: mirror  ; r = -1 is mirrored: q = q-1, r = 1
        lda #1
+       sta nr
        lda nq
        cmp nr
        bcs +
        ldy nr                  ; over the diagonal: mirror  ; q < r: swap q and r
        sta nr
        sty nq
+       lda nq
        clc
        adc nr
        cmp wmax                        ; beyond the computed area: skip
        beq +
        bcs _skip
+       lda nq                          ; x = q - r
        sec
        sbc nr
        ldx nr
        jsr where
        lda (ptt),y                     ; already boundary or ice: leave it
        bne _skip
        lda #1                          ; T = boundary
        sta (ptt),y
        lda (ptu),y
        sta (pth),y                     ; SH = U
        tya
        sta (ptu),y                     ; U = 0 (Y is 0 after "tya" here)
        sta (ptl),y
_skip   ldx dirn
        dex
        bpl _dir
        rts
; where(X = row, A = column): four pointers to the cell in U, T, SL, SH.
; Pointers to row X, column A. Y = 0
where   clc
        adc rowl,x
        sta ptu
        sta ptt
        sta ptl
        sta pth
        lda rowh,x
        adc #>U
        sta ptu+1
; the four arrays are 7 pages apart: only the high bytes differ
        adc #(>T)-(>U)
        sta ptt+1
        adc #(>SL)-(>T)
        sta ptl+1
        adc #(>SH)-(>SL)
        sta pth+1
        ldy #0
        rts
dq      .char 1,-1,0,0,1,-1             ; signed neighbour offsets in q ...
dr      .char 0,0,1,-1,-1,1             ; ... and r
rowl    .byte <range(26)*64+4           ; r*64 + 4, low ...
rowh    .byte >range(26)*64+4           ; ... and high byte
; d6a/b/c: x/6 with three rounding offsets; t6: x*256/6 in 16 bits.
        .align 256
d6a     .byte range(256)/6
d6b     .byte (range(256)+2)/6
d6c     .byte (range(256)+4)/6
t6l     .byte <(range(256)*256+3)/6
t6h     .byte >(range(256)*256+3)/6
