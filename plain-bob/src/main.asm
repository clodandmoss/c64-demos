;
; PLAIN BOB: all 120 orders of five bells, rung once each, in three views (ropes, 4D solid, clock).
; This file: start-up, main loop, the rope view, the raster interrupts, sprites and texts.
; Included: music.asm ($1000), and through tail.asm: scenes.asm (clock), solid.asm (solid),
; fline.asm (fast line). mk.sh assembles it to build/raw.prg and packs it with exomizer.
;
; Timing: a "blow" is 8 frames, a "row" (one order of the bells) is 6 blows = 48 frames.
; The music counts rows (trow); the pictures follow it.
;   trow 0-15 prelude, 16-135 the 120 changes (PRE = 16), then the ending, ROWS = 164.
;   ropes until trow 56, solid until 96, then the clock.
;
; Video: two complete pictures for double buffering:
;   bank 1: sprites $4000, screen $4800, bitmap $6000
;   bank 3: sprites $C000, screen $C800, bitmap $E000 (RAM under the KERNAL)
; $DD00 = 2 shows bank 1, 0 shows bank 3.

; PLAIN BOB. 120 orders of five bells, each one once, seen in three ways
; $0801 code, $1000 music, $8000 ropes. Bank 1: $4000 sprites, $4800 screen, $6000 bitmap. Bank 3 the same at $c000
; 6502i: allow illegal opcodes in the assembler
        .cpu "6502i"
; ---- zero page: main part ----
zp      = $fb
p1      = $02
p2      = $04
p3      = $06
t0      = $08
t1      = $09
t2      = $0a
t3      = $0b
; rope construction state
bt      = $0c           ; row of the rope under construction
b6      = $0d           ; char row in it, 0 to 5
bk      = $0e           ; its kind
ready   = $0f           ; hidden picture is complete
shown   = $10           ; 0 = bank 1, 1 = bank 3
scene   = $11
frame   = $12                           ; which caption set is active
txi     = $13
txlev   = $14
txto    = $15
late    = $16
key     = $17
lact    = $18
; ---- zero page: interrupt ----
; interrupt
s8      = $40                           ; frame within the row, 0..47
ys      = $41                           ; Y scroll value of the current frame
q0      = $42
q1      = $43
q2      = $44
q3      = $45
kd      = $46                           ; kind of the current row
pp      = $48           ; 6 pointers into the bell paths ; six 16-bit pointers into the bell paths
v11     = $54                           ; shadow copies of $D011, $D016, $D018, $DD00: written once per frame by the interrupt
v16     = $55
v18     = $56
vdd     = $57
shv     = $58
PH      = 196           ; line of the bells ; raster line where the bells hang
BELLP   = 0             ; sprite pointers ; first sprite pointer of the bell images / the bob / the text sprites
BOBP    = 16
TEXP    = 20
SCRA    = $4800
SCRB    = $c800
BMA     = $6000
BMB     = $e000

        .weak
DEBUG   = 0
        .endweak

; BASIC stub: "2026 SYS2064"
* = $0801
        .word +, 2026
        .null $9e, "2064"
+       .word 0
* = $0810
        jmp start

; shift: the whole rope area moves up one character row, copied from the shown picture into the
; hidden one (bitmap columns 2..38 in two halves of 148 bytes, and the 36 screen colour bytes).
; Unrolled over 18 rows. \1,\3 = source bitmap/screen, \2,\4 = destination.
; shift the shown picture up by one char row into the hidden one
shift   .macro
        ldx #0
-       .for r = 0, r < 18, r += 1
        lda \1+16+(r+1)*320,x
        sta \2+16+r*320,x
        lda \1+16+148+(r+1)*320,x
        sta \2+16+148+r*320,x
        .next
        inx
        cpx #148
        beq +
        jmp -
+       ldx #36
-       .for r = 0, r < 18, r += 1
        lda \3+2+(r+1)*40,x
        sta \4+2+r*40,x
        .next
        dex
        bmi +
        jmp -
+       rts
        .endm
; the two directions: bank 1 -> bank 3 and back
shab    #shift BMA, BMB, SCRA, SCRB
shba    #shift BMB, BMA, SCRB, SCRA
code1

* = $1000
        .include "music.asm"
code2

        .include "build/art.inc"
        .include "build/texts.inc"
; ---- start ----
start   sei
        cld
        ldx #$ff
        txs
        lda #$7f                        ; no CIA interrupts
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #0
        sta $d011
        sta $d015
        sta $d020
        sta $d021
        sta $d01a
        lda #$33                ; letters ; $01 = $33: character ROM visible at $D000
        sta $01
        ldx #0
; copy the lower/upper case character set to $CC00, for the text sprites
-       .for i = 0, i < 4, i += 1
        lda $d800+i*256,x
        sta $cc00+i*256,x
        .next
        inx
        bne -
        lda #$35
        sta $01                         ; $35: RAM + I/O
; again: the piece starts over from here
again   sei
; copy sprite images into both banks and clear the text sprite area $4500
        ldx #0                  ; sprites in both banks
-       lda sprd,x
        sta $4000,x
        sta $c000,x
        lda sprd+256,x
        sta $4100,x
        sta $c100,x
        lda sprd+512,x
        sta $4200,x
        sta $c200,x
        lda sprd+768,x
        sta $4300,x
        sta $c300,x
        lda sprd+1024,x
        sta $4400,x
        sta $c400,x
        lda #0
        sta $4500,x
        sta $4600,x
        sta $c500,x
        sta $c600,x
        inx
        bne -
; clear zero page $02-$5F
        ldx #$02
        lda #0
-       sta 0,x
        inx
        cpx #$60
        bne -
; how many SIDs, then start the music
        jsr sids
        jsr m_init
; rounds: bell x stands in place x; sw = 47 means the bell hangs still
        ldx #5
-       txa
        sta gcur,x
        lda #47
        sta sw,x
        lda #0
        sta dir,x
        sta flash,x
        dex
        bpl -
        jsr clrall
        jsr title
; $D011 $34: bitmap, screen on, 24 rows. $D016 $18: multicolour. $D018 $28: screen +$0800,
; bitmap +$2000. $DD00 = 2: bank 1
        lda #$14+$20
        sta v11
        lda #$18
        sta v16
        lda #$28
        sta v18
        lda #2
        sta vdd
        lda #6
        sta bt
        lda #1
        sta b6
; interrupt irqf at line 251, below the picture
        lda #<irqf
        sta $fffe
        lda #>irqf
        sta $ffff
        lda #251
        sta $d012
        lda #$1b
        sta $d011
        lda #1
        sta $d01a
        sta $d019
        cli

; main loop: once per frame (waits for the interrupt to increase "frame"), texts, then the
; routine of the current view through a jump table
loop    lda frame
-       cmp frame
        beq -
        jsr texts
        ldx scene
        lda scl,x
        sta p1
        lda sch,x
        sta p1+1
        jsr _go
; end of the piece: start over
        lda trow
        cmp #ROWS-1             ; the end: a while in the dark, then again
        bcc loop
        lda blow
        cmp #5
        bcc loop
        jmp again
_go     jmp (p1)
scl     .byte <t_rope,<t_solid,<t_rose
sch     .byte >t_rope,>t_solid,>t_rose

; sids: 3 SIDs or 1? Voice 3 of the SID at $D400 is held in reset with its test bit, then voice 3
; at $D420 is started. If there is no second chip, $D420 mirrors $D400, the write starts our own
; oscillator, and $D41B (oscillator 3 read-back) moves. Same test for $D440. Result A = 1 or 3.
; how many SIDs: write to the voice 3 at $d420 and look whether the one at $d400 moves
sids    lda #0
        sta $d412
        sta $d40e
        sta $d40f
        ldx #$08
        stx $d412
        ldx #$ff
        stx $d42f
        ldy #$20
        sty $d432
        jsr _mov
        bne _one
        lda #$08
        sta $d412
        stx $d44f
        sty $d452
        jsr _mov
        bne _one
        lda #3
        rts
_one    lda #1
        rts
; _mov: read $D41B 40 times, Z set if it never changed
_mov    lda #0
        sta t0
        lda $d41b
        sta t1
        ldx #40
-       lda $d41b
        eor t1
        ora t0
        sta t0
        dex
        bne -
        ldx #$ff
        ldy #$20
        lda t0
        rts

; clrall: clear both bitmaps and screens, colour RAM = dark grey
clrall  lda #0
        sta p1
        lda #$60
        sta p1+1
        jsr clr8k
        lda #$e0
        sta p1+1
        jsr clr8k
        ldx #0
        txa
-       .for i = 0, i < 4, i += 1
        sta SCRA+i*250,x
        sta SCRB+i*250,x
        .next
        inx
        cpx #250
        bne -
        lda #11
        ldx #0
-       .for i = 0, i < 4, i += 1
        sta $d800+i*250,x
        .next
        inx
        cpx #250
        bne -
        rts
; clr8k: 31 pages + 64 bytes = 8000 bytes from (p1); stops short of the vectors at $FFFA
clr8k   ldx #31                 ; 8000 bytes, the vectors stay
        lda #0
        tay
-       sta (p1),y
        iny
        bne -
        inc p1+1
        dex
        bne -
-       sta (p1),y
        iny
        cpy #$40
        bne -
        rts

; title: copy the big name (title.bin, 6 rows of 36 characters) to the bitmap and colour it
; the name, 36 x 6 chars from row 7
title   lda #<titd
        sta p1
        lda #>titd
        sta p1+1
        lda #<BMA+7*320+16
        sta p2
        lda #>BMA+7*320+16
        sta p2+1
        ldx #6
_r      ldy #0
-       lda (p1),y
        sta (p2),y
        iny
        bne -
        inc p1+1
        inc p2+1
-       lda (p1),y
        sta (p2),y
        iny
        cpy #32
        bne -
        lda p1
        clc
        adc #32
        sta p1
        bcc +
        inc p1+1
+       lda p2                  ; 320 - 256 ; next bitmap row is 320 bytes further: 256 (inc) + 64
        clc
        adc #64
        sta p2
        bcc +
        inc p2+1
+       dex
        bne _r
        ldx #35
-       txa
        lsr a
        lsr a
        tay
        lda titcol,y
        .for r = 7, r < 13, r += 1
        sta SCRA+r*40+2,x
        .next
        dex
        bpl -
        rts

; texts: two lines of 24 characters made of 8 sprites each (3 characters per sprite).
; txlev 0..4 is the brightness, txto its target. A new caption starts when trow reaches
; txrow[txi] and the old one has faded out.
; ---- texts ----
texts   lda txlev
        cmp txto
        bne _x                  ; still fading
        ldx txi
        lda trow
        cmp txrow,x
        bcc _x
        lda #0
        cmp txlev
        beq +
        sta txto
_x      rts
+       lda txnum,x
        inc txi
        tax
        lda txlo,x
        sta p1
        lda txhi,x
        sta p1+1
; build the 48 letters: character image from $CC00 into sprite data of both banks
        ldx #0                  ; 48 letters, three to a sprite
_c      txa
        tay
        lda (p1),y
        sta p2
        lda #0
        sta p2+1
        asl p2
        rol p2+1
        asl p2
        rol p2+1                        ; code * 8 + $CC00
        asl p2
        rol p2+1
        lda p2+1
        ora #$cc
        sta p2+1
        lda ltlo,x
        sta p3
        lda lthi,x
        sta p3+1
        stx t0
        ldy #0
        ldx #0
-       lda (p2),y
        sty t1
        ldy ly,x
        sta (p3),y
        pha
        lda p3+1
        eor #$80
        sta p3+1                        ; eor #$80 on the high byte: same address in the other bank ($45xx <-> $C5xx)
        pla
        sta (p3),y
        lda p3+1
        eor #$80
        sta p3+1
        ldy t1
        iny
        inx
        cpx #8
        bne -
        ldx t0
        inx
        cpx #48
        bne _c
        lda #4
        sta txto
        rts
; rows 0,3,..21 of a sprite; destination address of each of the 48 letters
ly      .byte 0,3,6,9,12,15,18,21
ltlo    .for i = 0, i < 48, i += 1
        .byte <($4500+((i%24)/3)*64+(i%24)%3+(i/24)*33)
        .next
lthi    .for i = 0, i < 48, i += 1
        .byte >($4500+((i%24)/3)*64+(i%24)%3+(i/24)*33)
        .next

; t_rope (main loop): while the rope view lasts, keep one hidden picture ahead: shift up one
; character row, draw the new bottom row, mark it ready. The interrupt flips it in.
; ---- ropes: main part ----
t_rope  lda trow
        cmp #PRE+40
        bcs _next
        lda ready
        beq +
        rts                             ; the interrupt has not used the last picture yet
+       lda shown
        bne +
        jsr shab
        jmp _new
+       jsr shba
_new    jsr newrow
        inc b6
        lda b6
        cmp #6
        bcc +
        lda #0
        sta b6
        inc bt
+       lda #1
        sta ready
        rts
_next   jmp i_solid

; kindof: A = row number -> shape of the row: 0 "5" (swap 1-2 and 3-4), 1 "1" (swap 2-3 and 4-5),
; 2 plain lead end, 3 bob, 4 straight, 5 first change, 6 last change
; A = row, gives its kind: 0 to 3 as chgof, 4 straight, 5 first, 6 last
kindof  sec
        sbc #PRE
        bcc _s
        beq _f
        cmp #119
        beq _l
        bcs _s
        jmp chgof
_s      lda #4
        rts
_f      lda #5
        rts
_l      lda #6
        rts

; gchg: apply change number A to gcur, the order of the bells as drawn (the music keeps its own
; copy in cur, because the picture runs ahead of the sound)
; change A for the order in gcur
gchg    jsr chgof
        sta t0
        tax
        ldy chga,x
        jsr gswap
        ldx t0
        ldy chgb,x
        bmi gcx
gswap   lda gcur,y
        pha
        lda gcur+1,y
        sta gcur,y
        pla
        sta gcur+1,y
gcx     rts

; newrow: draw the next character row (8 lines) of the braid at the bottom (row 18).
; Every 6 such rows make one row of the peal: then the order changes and new strand colours.
newrow  lda b6
        bne _same
        lda bt
        cmp #PRE+1
        bcc +
        cmp #PRE+121
        bcs +
        sbc #PRE
        jsr gchg
; colour of each lane: the bell that is in it. Before the changes start, ropes appear one by one
+       ldx #5                  ; colours of the strands
-       lda bt
        cmp #PRE
        bcs +
        sec
        sbc #8
        bcc _off
        sta t0
        cpx t0
        beq +
        bcs _off
+       ldy gcur,x
        lda colpair,y
        bne +
_off    lda #0
+       sta rcol,x
        dex
        bpl -
        lda #0
        sta rcol+6
; p1 = bitmap of this kind of row (6 * 192 bytes), p2 = owner map (6 * 24 bytes: which strand
; each character belongs to), both offset by b6
_same   lda bt
        jsr kindof
        sta bk
        asl a
        tax
        lda kbm,x
        ldy b6
        clc
        adc r6l,y
        sta p1
        lda kbm+1,x
        adc r6h,y
        sta p1+1
        lda kow,x
        clc
        adc r6o,y
        sta p2
        lda kow+1,x
        adc #0
        sta p2+1
        lda shown                       ; draw into the hidden bank
        bne _a
        ldy #0
; 24 characters from column 8; screen byte = two colours of the owning strand (rcol)
-       lda (p1),y
        sta BMB+18*320+64,y
        iny
        cpy #192
        bne -
        ldy #23
-       lda (p2),y
        tax
        lda rcol,x
        sta SCRB+18*40+8,y
        dey
        bpl -
        jmp _num
_a      ldy #0
-       lda (p1),y
        sta BMA+18*320+64,y
        iny
        cpy #192
        bne -
        ldy #23
-       lda (p2),y
        tax
        lda rcol,x
        sta SCRA+18*40+8,y
        dey
        bpl -
; order in figures at the right and number of the row at the left
; the order in figures at the right, the number of the row at the left
_num    lda #>BMA+18*320
        ldx #>SCRA+18*40
        ldy shown
        bne +
        lda #>BMB+18*320
        ldx #>SCRB+18*40
+       sta p2+1
        stx p3+1
        lda #<BMA+18*320
        sta p2
        lda #<SCRA+18*40
        sta p3
; clear bitmap columns 2-4 and 33-38 of the new row
        ldy #16                 ; clear columns 2 to 4 and 33 to 38
        lda #0
-       sta (p2),y
        iny
        cpy #40
        bne -
        inc p2+1
        ldy #8
-       sta (p2),y
        iny
        cpy #56
        bne -
        dec p2+1
        lda b6
        bne _x
        lda bt
        cmp #8
        bcc _x
; for each bell: a digit in its colour under its place
        lda #0
        sta t2
_d      ldx t2
        lda rcol,x
        beq _dn
        pha
        txa
        clc
        adc #33
        tay
        pla
        sta (p3),y
        lda gcur,x
        clc
        adc #1
        jsr digit
_dn     inc t2
        lda t2
        cmp #6
        bne _d
; row number = trow of this row minus 15, as three decimal digits by repeated subtraction
        lda bt
        sec
        sbc #PRE-1
        bcc _x
        beq _x
        ldx #0
-       cmp #100
        bcc +
        sbc #100
        inx
        bne -
+       stx t2
        ldx #0
-       cmp #10
        bcc +
        sbc #10
        inx
        bne -
+       stx t3
        pha
        lda #$cb                        ; colour byte of the number
        ldy #2
        sta (p3),y
        iny
        sta (p3),y
        iny
        sta (p3),y
        pla
        jsr digit
        lda t2
        ora t3
        beq _x
        lda t3
        ldy #3
        jsr digit
        lda t2
        beq _x
        ldy #2
        jsr digit
_x      rts
; digit: copy 8 bytes of figure A into column Y of the bitmap row at p2
; figure A in column Y of the row at p2
digit   asl a
        asl a
        asl a
        tax
        tya
        asl a
        asl a
        asl a
        sta p1
        lda p2+1
        adc #0
        sta p1+1
        lda p1
        clc
        adc p2
        sta p1
        bcc +
        inc p1+1
+       ldy #0
-       lda digd,x
        sta (p1),y
        inx
        iny
        cpy #8
        bne -
        rts

; tables: tile and owner map per kind, offsets per character row
kbm     .for i = 0, i < 7, i += 1
        .word roped+i*1152
        .next
kow     .for i = 0, i < 7, i += 1
        .word ownd+i*144
        .next
r6l     .byte <0,<192,<384,<576,<768,<960
r6h     .byte >0,>192,>384,>576,>768,>960
r6o     .byte 0,24,48,72,96,120
gcur    .fill 6
rcol    .fill 7

; ---- interrupts ----
; irqf, line 251: music first (stable timing for the sound), bell animation, the view's own
; sprite routine, then VIC registers and sprites for the next frame. Finally choose the next
; interrupt: irqb (rope view) or irqt (captions).
; ---- interrupts ----
irqf    pha
        txa
        pha
        tya
        pha
        lda #1
        sta $d019                       ; acknowledge
        jsr m_play
        lda blow                        ; s8 = blow * 8 + frame of the blow = frame within the row
        asl a
        asl a
        asl a
        adc mfr
        sta s8
        jsr bells
        lda scene
        beq _r
        cmp #1
        beq _s
        jsr q_rose
        jmp _w
_s      jsr q_solid
        jmp _w
_r      jsr q_rope
_w      lda v11
        sta $d011
        lda v16
        sta $d016
        lda v18
        sta $d018
        lda vdd
        sta $dd00
; copy the sprite shadow arrays to the VIC; sprite pointers into both screens
        ldx #7
        ldy #14
-       lda sx,x
        sta $d000,y
        lda sy,x
        sta $d001,y
        lda sp,x
        sta SCRA+$3f8,x
        sta SCRB+$3f8,x
        lda sc,x
        sta $d027,x
        dey
        dey
        dex
        bpl -
        lda sxm
        sta $d010
        lda smc
        sta $d01c
        lda sen
        sta $d015
        lda #0
        sta $d025
        sta $d01b
        sta $d017
        sta $d01d
        lda #1
        sta $d026
; every 4th frame: move the caption brightness one step
        dec txw                 ; light of the text
        bpl _t
        lda #3
        sta txw
        lda txlev
        cmp txto
        beq _t
        bcc +
        dec txlev
        bpl _t
+       inc txlev
_t      inc frame
; rope view: bells hang at line 196, after that switch the picture off there
        lda scene
        bne +
        lda trow
        cmp #6
        bcc +
        lda #PH
        ldx #<irqb
        ldy #>irqb
        bne _v
+       lda #218
        ldx #<irqt
        ldy #>irqt
_v      sta $d012
        stx $fffe
        sty $ffff
        pla
        tay
        pla
        tax
        pla
        rti
; irqb: $D011 | $70 sets ECM together with bitmap mode, an invalid combination that shows only
; black (sprites stay). This blanks everything below the bells without touching memory.
; below the bells: no picture
irqb    pha
        lda ys
        ora #$70
        sta $d011
        lda #218
        sta $d012
        lda #<irqt
        sta $fffe
        lda #>irqt
        sta $ffff
        lda #1
        sta $d019
        pla
        rti
; irqt, line 218: re-use all eight sprites as text sprites at Y 227, hires, colour from the
; fade ramp. Then back to irqf.
; text sprites
irqt    pha
        txa
        pha
        lda #1
        sta $d019
        ldx txlev
        lda ramp,x
        .for i = 0, i < 8, i += 1       ; colour of all 8 sprites
        sta $d027+i
        .next
        .for i = 0, i < 8, i += 1
        lda #<(88+i*24)
        sta $d000+i*2
        .next
        lda #$80                        ; sprite 7 is beyond X = 255
        sta $d010
        lda #227
        .for i = 0, i < 8, i += 1
        sta $d001+i*2
        .next
        lda #0
        sta $d01c
        ldx txlev
        beq +
        ldx #$ff
+       stx $d015
        ldx #TEXP
        .for i = 0, i < 8, i += 1
        stx SCRA+$3f8+i
        stx SCRB+$3f8+i
        inx
        .next
        lda #251
        sta $d012
        lda #<irqf
        sta $fffe
        lda #>irqf
        sta $ffff
        pla
        tax
        pla
        rti
; fade colours: black, dark grey, grey, light grey, white
ramp    .byte 0,11,12,15,1
txw     .byte 0

; bells: per frame: count down the white flash, advance the swing animation; a bell struck by the
; music restarts its swing in the other direction
; strikes and swings
bells   ldx #5
-       lda flash,x
        beq +
        dec flash,x
+       lda sw,x
        cmp #47
        bcs +
        inc sw,x
+       dex
        bpl -
        ldx struck
        bmi +
        lda #0
        sta sw,x
        lda dir,x
        eor #15
        sta dir,x
        lda #4
        sta flash,x
+       rts

; q_rope (interrupt): smooth scroll, picture flip and the bells on the rope ends
; picture and bells of the ropes
q_rope  lda trow
        cmp #PRE+40
        bcs _off
        cmp #6
        bcs +
        lda #0
        sta sen
        rts
_off    lda #0
        sta sen
        lda #$04
        sta v11
        rts
; one pixel per frame: YSCROLL = (4 - frame) mod 8
+       lda s8
        and #7
        sta q0
        lda #4
        sec
        sbc q0
        and #7
        sta ys
        ora #$30
        sta v11
; at fine scroll position 5 the next picture (shifted one row) must be ready: flip banks
        lda q0
        cmp #5
        bne _nf
        lda ready
        bne +                           ; late++ = picture was not finished in time (red border in the debug build)
        inc late
        .if DEBUG
        lda #2
        sta $d020
        .fi
        jmp _nf
+       lda #0
        sta ready
        lda shown
        eor #1
        sta shown
        tax
        lda ddv,x
        sta vdd
; first frame of a row: kind of the row, and six pointers into its x paths (48 lines each)
_nf     lda s8
        bne _nk
        lda trow                ; new row: its kind and the paths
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
_nk     lda #0
        sta sxm
        sta sen
        sta smc
; for every lane: bell number cur[lane], swing frame, colour, x from the path
        ldx #5
_b      stx q0
; which rope is on top: the lower sprite number wins, and "over" says which way the plait goes
        txa                     ; which sprite: the upper rope has the lower number
        ldy kd
        ldx over,y
        beq +
        eor #$ff
        clc
        adc #6
+       sta q1
        lda q0
        asl a
        tax
        lda (pp,x)
        sta q2
        inc pp,x
        bne +
        inc pp+1,x
+       lda trow
        cmp #PRE
        bcs +
        sbc #7
        bcc _nx
        cmp q0
        bcc _nx
+       ldx q0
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
_c      ldx q1
        sta sc,x
        tya
        sta sp,x
        lda #PH-1
        sta sy,x
        lda belldx,y                    ; sprite X = frame offset + 76 + rope position
        clc
        adc #76
        clc
        adc q2
        sta sx,x
        bcc +
        lda sxm
        ora bits,x
        sta sxm
+       lda sen
        ora bits,x
        sta sen
        sta smc
_nx     ldx q0
        dex
        bpl _b
        rts
; data of the sprite shadow registers and bell states
ddv     .byte 2,0
over    .byte 0,1,0,1,0,0,1
bits    .byte 1,2,4,8,16,32,64,128
kpa     .for i = 0, i < 7, i += 1
        .word pathd+i*288
        .next
sx      .fill 8
sy      .fill 8
sp      .fill 8
sc      .fill 8
sxm     .byte 0
sen     .byte 0
smc     .byte 0
sw      .fill 6
dir     .fill 6
flash   .fill 6
        .include "tail.asm"
