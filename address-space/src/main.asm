; NOTE: the program around the ray caster. The picture shows the memory this
; program runs in.
;
; Memory map (also the "streets" you fly over):
;   $0000 zero page         $0100 stack          $0400 / $0800 two screens
;   $0c00 wave tables       $1000 ray.asm        $2000 charset + font
;   $2540 reticle sprite    $2800 this code      $4000 math tables
;   $6000 player, music, flight path             $a600-$cfff empty ("nothing")
;   $d000 chips             $e000-$ffff empty
; Main loop: draw the 3D view into the hidden screen, flip, update status line and
; effects. The raster interrupt paints the sky colours, plays the music, moves the
; camera and types the captions.
; Address Space: a flight through the live memory of this machine
        .cpu "6502"
SCRA    = $0400
SCRB    = $0800
CITY    = 1                     ; CITY = 1: player.asm uses lastbar / loopbar
NSID    = 3
NSV     = 9
NCH     = 18
SPEED   = 7                     ; 7 frames per row, 16 rows: 112 frames per bar
ROWS    = 16
WT_     = $0c00         ; wave table
WC_     = $0c40         ; wave columns
rl      = $0c80         ; colour lines
rcol    = $0c94
curfg   = $0ca8
FREE1   = $a6                   ; first empty page
; Zero page. cx/cy = camera position 8.16, ca = heading, cz = height (16 bit),
; dx_/dy_/da/dz = change per frame, kp = current flight key, k32 = frames left.
; rix/hudi = index in the raster colour list.
; zero page of the interrupt
cx      = $50
cy      = $53
ca      = $56
cz      = $58
dx_     = $5a
dy_     = $5d
da      = $60
dz      = $62
kp      = $64
k32     = $66
rix     = $67
hudi    = $68
top     = $69
cp      = $6a
twait   = $6c
tcol    = $6d
tph     = $6e           ; typing: 0 wait for time, 1 first line, 2 second line
pcl_    = $6f
pch_    = $70
clk     = $71
free    = $72
joy     = $73
ojoy    = $74
shot    = $75
sel     = $76
t0_     = $77
t1_     = $78
q0      = $79
q1      = $7b
wsh     = $7d           ; asked sky shift
osh     = $7e
lastbar = $7f
letters = $80           ; the last 32 letters pass by here
loopbar = $a0
; zero page of the main program
buf     = $a4
pal     = $a5
pp0     = $a6
amp     = $a8
wt1     = $a9
wt2     = $aa
sy      = $ab
mpg     = $ac
tb      = $ad
r0_     = $ae
hv      = $af
sinkon  = $b0
wantb   = $b1

* = $0801
        .word +, 2026
        .null $9e, format("%d", start)
+       .word 0
        .enc "scr"
        .cdef " ~", 64
; the renderer
* = $1000
        .include "ray.asm"
        .cerror * > $2000
; charset: 64 picture glyphs ($2000) and the font ($2200), build/chars.bin
* = $2000
        .binary "build/chars.bin"
; Sprite at $2540 (pointer $95): corner marks around the byte in the middle.
* = $2540
        .byte %11100000,%00000111,0, %10000000,%00000001,0, %10000000,%00000001,0
        .fill 27
        .byte %10000000,%00000001,0, %10000000,%00000001,0, %11100000,%00000111,0
        .fill 18
        .fill 1
; Startup.
* = $2800
start   sei
        cld
        ldx #$ff
        txs
        lda #$35                ; RAM everywhere except I/O
        sta $01
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #0
        sta $d011
        sta $d020
        sta $d021
        ; Clear zero page $02..$f9, $0200-$03ff and $0c00-$0fff.
        sta $d015
        tax
-       sta $02,x
        inx
        cpx #$f8
        bne -
        tax
-       sta $0200,x
        sta $0300,x
        sta $0c00,x
        sta $0d00,x
        sta $0e00,x
        sta $0f00,x
        inx
        bne -
        ; Clear $a600-$cfff and $e000-$ffff: empty memory = empty land. (The first two
        ; loads here are leftovers and have no effect.)
        ldy #$fb        ; the void has to be empty: $a600-$cfff and $e000 up
        lda #>path+$ff
        lda #0
        sta q0
        lda #FREE1
        sta q0+1
        ldy #0
-       lda #0
        sta (q0),y
        iny
        bne -
        inc q0+1
        lda q0+1
        cmp #$d0
        bne +
        lda #$e0
        sta q0+1
+       cmp #0
        bne -
        ; Both screens: rows 0..18 char 0, rows 19..24 char 64 (= space, see .cdef).
        ldx #0          ; both screens empty
-       txa
        lda #0
        .for i := 0, i < 1000, i += 250
        sta SCRA+i,x
        sta SCRB+i,x
        .next
        inx
        cpx #250
        bne -
        ldx #0
        lda #64
-       sta SCRA+760,x
        sta SCRB+760,x
        inx
        cpx #240
        bne -
        ; Colour RAM of the text rows. Row 20 = caption line 1, row 22 = line 2, 24 = status.
        ldx #39
-       lda #1
        sta $d800+800,x
        lda #15
        sta $d800+880,x
        lda #11
        sta $d800+760,x
        sta $d800+840,x
        sta $d800+920,x
        lda #12
        sta $d800+960,x
        lda #$5c
        dex
        bpl -
        ; IRQ, NMI and reset vectors in RAM.
        ldx #$f0        ; the door: vectors
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<nmi
        sta $fffa
        sta $fffc
        lda #>nmi
        sta $fffb
        sta $fffd
        lda #128
        sta lastbar
        lda #127
        sta loopbar
        jsr p_init
        lda #(SKIP-1)&255       ; the next preload fetches bar SKIP
        sta bar
        jsr preload
        lda #<caps
        sta cp
        lda #>caps
        sta cp+1
        lda #<path+SKIP*21      ; one flight key per 32 frames, 6 bytes: 21 bytes per bar
        sta kp
        lda #>path+SKIP*21
        sta kp+1
        lda #1
        sta k32
        lda #255
        sta pal
        sta osh
        lda #>SCRB
        sta buf                 ; first hidden screen
        jsr loadkey
        jsr palette
        jsr lines
        lda #$2542/64           ; leftover: overwritten by the next line
        lda #$95        ; reticle
        ; Reticle sprite in the middle of the view.
        sta SCRA+$3f8
        sta SCRB+$3f8
        lda #176
        sta $d000
        lda #112
        sta $d001
        lda #0
        sta $d010
        sta $d017
        sta $d01c
        sta $d01d
        sta $d01b
        lda #1
        sta $d027
        lda #$18
        sta $d018
        lda #$08
        sta $d016
        ; $dc00 as output for joystick / keyboard scanning.
        lda #$ff
        sta $dc02
        sta $dc00
        lda #0
        sta $dc03
        sta rix
        lda rl
        sta $d012
        lda #$5b                ; $5b: extended colour mode, display on, yscroll 3
        sta $d011
        lda #1
        sta $d01a
        sta $d019
        cli
; Main loop, one pass per picture (several frames).
loop    jsr snap
        jsr palette
        lda buf
        jsr target
        jsr render
        lda #$18
        ldx buf
        cpx #>SCRA
        beq +
        lda #$28
+       sta $d018               ; $18 = screen $0400, $28 = screen $0800, both with charset $2000
        txa
        eor #(>SCRA)^(>SCRB)    ; swap drawing screen: $04 <-> $08
        sta buf
        jsr hud
        jsr wave
        jsr sink
        jsr melt
        ; After bar 127 row 13 the program erases itself.
        lda bar
        cmp #127
        bne loop
        lda row
        cmp #13
        bcc loop
        jmp die

; Copy the camera state (changed by the interrupt) with interrupts off.
; Where am I now
snap    sei
        lda cx+1
        sta cax
        lda cx+2
        sta cax+1
        lda cy+1
        sta cay
        lda cy+2
        sta cay+1
        lda ca+1
        sta cang
        lda cz+1
        sta camh
        cli
        ; Horizon line: 72, moved up to 1/4 line per unit of height above 100.
        sec             ; high up I look down
        sbc #100
        bcs +
        lda #0
+       lsr a
        lsr a
        sta tm_
        lda #72
        sec
        sbc tm_
        sta hz
        lsr a
        lsr a
        lsr a
        sec
        sbc #9
        sta wsh                 ; wsh = shift of the sky colours in character rows
        rts

; Palette by bar. A record: $d022, $d023, $d024, view distance, 19 colour RAM
; values (window colour per screen row), sky row list, 255, sky colours.
; Colours of this part of the story
palette ldx #255
-       inx
        lda bar
        cmp #255
        bne +
        lda #0
+       cmp palb+1,x
        bcs -
        cpx pal
        bne +
        rts
+       stx pal
        lda pall,x
        sta pp0
        lda palh,x
        sta pp0+1
        ldy #0
        lda (pp0),y
        sta $d022
        iny
        lda (pp0),y
        sta $d023
        iny
        lda (pp0),y
        sta $d024
        iny
        lda (pp0),y
        sta farr
        ldx #0
        iny
_r      lda (pp0),y
        sta curfg,x
        iny
        inx
        cpx #19
        bne _r
        lda #255
        sta osh
        lda #<$d800
        sta q1
        lda #>$d800
        sta q1+1
        ldx #0
_f      ldy #39
        lda curfg,x
-       sta (q1),y
        dey
        bpl -
        lda q1
        clc
        adc #40
        sta q1
        bcc +
        inc q1+1
+       inx
        cpx #19
        bne _f
        rts

; Status line: address and value of the byte in the middle of the view, the name
; of that memory area, and where the program was interrupted ("pc").
; --- numbers: which byte do I look at ---------------------------------------------
hud     lda tset
        beq _none
        lda tgt+1
        ldx #3
        jsr hex
        lda tgt
        ldx #5
        jsr hex
        ldy #0
        lda (tgt),y
        ldx #12
        jsr hex
        lda tgt+1               ; look up the area by page number
        ldx #255
-       inx
        cmp dpage+1,x
        bcs -
        lda dname,x
        tax
        ldy #0
-       lda names,x
        sta SCRA+960+17,y
        sta SCRB+960+17,y
        inx
        iny
        cpy #10
        bne -
        lda #"$"
        sta SCRA+960+2
        sta SCRB+960+2
        lda #"="
        sta SCRA+960+9
        sta SCRB+960+9
        lda #"$"
        sta SCRA+960+11
        sta SCRB+960+11
        bne _pc
_none   ldx #26
        lda #" "
-       sta SCRA+960,x
        sta SCRB+960,x
        dex
        bpl -
; pc is taken from the interrupt's return address on the stack
_pc     lda pch_
        ldx #34
        jsr hex
        lda pcl_
        ldx #36
        jsr hex
        ldx #3
-       lda pct,x
        sta SCRA+960+30,x
        sta SCRB+960+30,x
        dex
        bpl -
        rts
pct     .text "pc $"
hex     pha
        lsr a
        lsr a
        lsr a
        lsr a
        jsr _d
        pla
        and #15
_d      tay
        lda digits,y
        sta SCRA+960,x
        sta SCRB+960,x
        inx
        rts
digits  .text "0123456789abcdef"
dpage   .byte 0,1,2,4,$0c,$10,$20,$28,$40,$56,$60,>path,FREE1,$b4,$c0,$d0,$d4,$d8,$dc,$e0,$ff
dname   .byte 0,10,20,30,120,40,50,60,70,120,80,90,120,100,120,110,130,140,110,120,150
names   .text "zero page ","the stack ","notes     ","the screen","my eye    ","letters   ","my mind   ","the tables","the song  ","the way   "
        .text "the wave  ","the chips ","nothing   ","sound chip","colours   ","the door  "

; --- something in the nothing --------------------------------------------------------
; Bars 94..114: writes a moving wave into the empty area $b470-$bf87 (12 pages of
; 24 bytes). The towers there are those bytes, so the wave is visible as buildings.
wave    lda bar
        cmp #94
        bcc +
        cmp #115
        bcc _on
+       rts
_on
        lda amp
        cmp #104
        bcs +
        adc #2
        sta amp
        ; amplitude rises by 2 per pass: WT = amp * sine / 256
        ldy #63         ; the wave grows
-       ldx wsin,y
        lda amp
        #mul
        sta WT_,y
        dey
        bpl -
+       lda wt1
        clc
        adc #2
        sta wt1
        inc wt2
        ldy #23
        lda wt1
-       clc
        adc #5
        and #63
        tax
        lda WT_,x
        sta WC_,y
        txa
        dey
        bpl -
        lda #$70
        sta pp0
        lda #$b4
        sta pp0+1
_r      lda pp0+1
        asl a
        asl a
        asl a
        adc wt2
        and #63
        tax
        lda WT_,x
        sta r0_
        ldy #23
-       lda WC_,y
        clc
        adc r0_
        sta (pp0),y
        dey
        bpl -
        inc pp0+1
        lda pp0+1
        cmp #$c0
        bne _r
_x      rts

; Bars 114..126: as the camera moves north, pages ahead of it are shifted right
; (heights halve) and finally cleared. Only memory that is no longer needed: the
; empty area, flown parts of the flight path, patterns and order entries of bars
; already played (lib2.py puts the late patterns after "patnew" for this).
; --- giving it back: rows ahead of me sink, only bytes nobody needs any more --------------
sink    lda bar
        cmp #114
        bcc _x
        cmp #127
        bcs _x
        lda free
        bne _x
        lda sinkon
        bne +
        inc sinkon
        lda cay+1
        sta sy
+       lda sy          ; one step for every row I moved
        cmp cay+1
        beq _x
        bcc _x
        dec sy
        lda #10
        jsr _one
        lda #8
        jsr _one
        lda #6
        jsr _one
        lda #4
        jmp _one
_x      rts
; _one(A): page = camera row - A.
_one    sta tb
        lda sy
        sec
        sbc tb
        tay
        ldx #0          ; may this page go
        cmp #FREE1
        bcs _void
        cmp #(>path)+9
        bcs _x
        cmp #>path
        bcs _yes
        cmp #>patnew
        bcs _x
        cmp #(>patold)+1
        bcs _yes
        cmp #>ordold
        bcc _x
        cmp #(>ordold)+18
        bcs _x
        ; Order lists: one page per track, offsets 224.. are bars 112..127: keep those.
        sty _l2+2       ; the last bars are still to be played: spare x = 224 up
        sty _z2+2
        ldy tb
        cpy #4                  ; at distance 4 the page is zeroed
        beq _zer2
_l2     lsr $1000,x
        inx
        cpx #224
        bne _l2
        rts
_zer2   lda #0
_z2     sta $1000,x
        inx
        cpx #224
        bne _z2
        rts
_void   cmp #$d0
        bcs _x
_yes    sty _l+2
        sty _z+2
        ldy tb
        cpy #4
        beq _zero
_l      lsr $1000,x
        inx
        bne _l
        rts
_zero   lda #0
_z      sta $1000,x
        inx
        bne _z
        rts

; From bar 125: halve every byte of the 22 table pages, one page per pass, three
; passes. The picture falls apart because the arithmetic is gone.
; --- the tables go: distance and size lose their meaning -------------------------------------
melt    lda bar
        cmp #125
        bcc _x
        lda free
        bne _x
        lda mpg
        cmp #22*3
        bcs _x
-       cmp #22
        bcc +
        sbc #22
        bcs -
+       clc
        adc #>sqlo
        sta _l+2
        inc mpg
        ldx #0
_l      lsr $4000,x
        inx
        bne _l
_x      rts

; The end. Copies a small eraser to the stack page ($0100) and wipes all RAM from
; $0200 to $ffff, then resets through the KERNAL ($fce2).
; --- the end is real -----------------------------------------------------------------------------
die     sei
        lda #$7f
        sta $dc0d
        lda #0
        sta $d01a
        sta $d015
        ldx #24
-       sta $d400,x
        sta $d420,x
        sta $d440,x
        dex
        bpl -
        jsr fminit
        ldx #_end-_go
-       lda _go,x
        sta $0100,x
        dex
        bpl -
        ldx #$ff
        txs
        jmp $0100
_go     .logical $0100          ; .logical: assembled for address $0100, stored here
        lda #$34        ; all RAM  ; $01 = $34: no I/O, RAM everywhere, so the wipe reaches $d000-$dfff RAM
        sta $01
        ldy #0
        sty $f0
        lda #$02
        sta $f1
_p      lda #$35                ; I/O back for a moment to show the page number in the border
        sta $01
        lda $f1
        sta $d020
        lda #$34
        sta $01
        tya
-       sta ($f0),y
        iny
        bne -
        inc $f1
        bne _p
        lda #$37                ; KERNAL and BASIC back
        sta $01
        jmp $fce2
        .here
_end

; --- fifty times a second ---------------------------------------------------------------------------
nmi     rti
; Raster interrupt. rl/rcol = list of (line, background colour). Every entry sets
; $d021 for the next band; the last two entries are the text area and the frame
; work.
irq     pha
        txa
        pha
        tya
        pha
        ldx rix
        lda rcol,x
        ldy #5                  ; short delay so that the colour change falls in the border
-       dey
        bne -
        sta $d021
        inx
        stx rix
        lda rl,x
        sta $d012
        asl $d019               ; acknowledge the raster interrupt
        cpx hudi
        bcc _q
        bne _frame
        ; Line 202: rows 19..24 are normal text mode ($1b, extended colour off).
        lda #$1b        ; text below
        sta $d011
        jmp _q
; Line 252, once per frame: top sky colour, extended colour mode on, then music,
; camera, captions and the colour list for the next frame.
_frame  lda top
        sta $d021
        lda #$5b
        sta $d011
        lda #0
        sta rix
        cld
        ; Return address on the stack = where the main program was interrupted.
        tsx             ; where was the program just now
        lda $0105,x
        sta pcl_
        lda $0106,x
        sta pch_
        inc clk
        jsr p_play
        jsr move
        jsr words
        jsr lines
        lda rl
        sta $d012
        lda #$ff
        sta $d019
_q      pla
        tay
        pla
        tax
        pla
        rti

; Rebuild the raster list when the horizon moved (wsh changed): sky colour
; borders move with it. Rows above the screen only change the top colour.
; Colour lines of the sky, moved with the horizon
lines   lda wsh
        cmp osh
        beq _x
        sta osh
        ldx pal
        lda pall,x
        sta q0
        lda palh,x
        sta q0+1
        ldy #23
        ldx #0
-       lda (q0),y      ; rows until 255
        cmp #255
        beq +
        iny
        inx
        bne -
+       stx t0_         ; number of colours; colour i is at y+1+i
        iny
        sty t1_
        ldy t1_
        lda (q0),y
        sta top
        ldx #0          ; out
        lda #23
        sta sel
_l      dec t0_
        beq _e
        inc sel
        inc t1_
        ldy sel
        lda (q0),y
        clc
        adc wsh
        beq _top
        bmi _top
        cmp #19
        bcs _e
        asl a
        asl a
        asl a
        adc #50
        sta rl,x
        ldy t1_
        lda (q0),y
        sta rcol,x
        inx
        bne _l
_top    ldy t1_
        lda (q0),y
        sta top
        jmp _l
_e      lda #202
        sta rl,x
        lda #0
        sta rcol,x
        inx
        stx hudi
        lda #252
        sta rl,x
        lda #0
        sta rcol,x
_x      rts

; Load flight key at kp: X (2 bytes), Y (2), heading, height; and the per frame
; deltas to the next key (difference / 32).
; The way: a key every 32 pictures, straight lines between
loadkey ldy #1
        lda #0
        sta cx
        sta cy
        sta ca
        sta cz
        lda (kp),y
        sta cx+2
        dey
        lda (kp),y
        sta cx+1
        ldy #2
        lda (kp),y
        sta cy+1
        iny
        lda (kp),y
        sta cy+2
        iny
        lda (kp),y
        sta ca+1
        iny
        lda (kp),y
        sta cz+1
        ldy #6          ; steps = difference / 32
        lda (kp),y
        sec
        sbc cx+1
        sta dx_
        iny
        lda (kp),y
        sbc cx+2
        ldx #dx_
        jsr _by32
        ldy #8
        lda (kp),y
        sec
        sbc cy+1
        sta dy_
        iny
        lda (kp),y
        sbc cy+2
        ldx #dy_
        jsr _by32
        ldy #10
        lda (kp),y
        sec
        sbc ca+1
        ldx #da
        jsr _by8
        iny
        lda (kp),y
        ldx #0
        cmp cz+1
        bcs +
        dex
+       sec
        sbc cz+1
        stx t0_         ; height is unsigned: sign by compare
        ldx #dz
        jsr _by8s
        lda kp
        clc
        adc #6
        sta kp
        bcc +
        inc kp+1
+       lda #32
        sta k32
        rts
; Sign extend the 16 bit difference to 24 bit and multiply by 8 (= /32 in 8.16).
_by32   sta $01,x       ; 16 bit to 24 bit, times 8
        sta $02,x
        ldy #0
        asl a
        bcc +
        dey
+       sty $02,x
        lda $01-1+1,x
        ldy #3
-       asl $00,x
        rol $01,x
        rol $02,x
        dey
        bne -
        rts
_by8    ldy #0                  ; heading: signed 8 bit difference, so it turns the short way
        sty t0_
        cmp #0
        bpl _by8s
        dec t0_
_by8s   sta $00,x
        lda t0_
        sta $01,x
        ldy #5          ; key difference / 32 in 8.8 = difference * 8
        ldy #3
-       asl $00,x
        rol $01,x
        dey
        bne -
        ldy #10                 ; the caller continues with Y = 10
        rts

; Once per frame: joystick in port 2, Space, else follow the flight path.
move    lda $dc00       ; stick in port 2
        eor #$ff
        and #$1f
        sta joy
        ; $dc00 = $7f selects keyboard column 7; bit 4 of $dc01 = Space
        lda #$7f
        sta $dc00
        lda $dc01
        ldx #$ff
        stx $dc00
        and #$10
        bne +
        lda free        ; space: back to the story at the next even bar
        sta wantb
+       lda wantb
        beq +
        jsr back
+       lda free
        bne _hand
        lda joy
        beq _auto
        jsr takeit
        jmp _hand
_auto   dec k32
        bne +
        lda bar         ; past the end: stay
        cmp #255
        beq _s
        jsr loadkey
        rts
_s      jsr loadkey
        rts
+       clc
        lda cx
        adc dx_
        sta cx
        lda cx+1
        adc dx_+1
        sta cx+1
        lda cx+2
        adc dx_+2
        sta cx+2
        clc
        lda cy
        adc dy_
        sta cy
        lda cy+1
        adc dy_+1
        sta cy+1
        lda cy+2
        adc dy_+2
        sta cy+2
        clc
        lda ca
        adc da
        sta ca
        lda ca+1
        adc da+1
        sta ca+1
        clc
        lda cz
        adc dz
        sta cz
        lda cz+1
        adc dz+1
        sta cz+1
        rts
; Manual flight. Stick: turn and move. Fire + stick: height. Fire released without
; height change: write 0 into the byte in the middle of the view (a real write).
_hand   lda joy         ; left, right
        and #4
        beq +
        lda ca
        sec
        sbc #200
        sta ca
        bcs +
        dec ca+1
+       lda joy
        and #8
        beq +
        lda ca
        clc
        adc #200
        sta ca
        bcc +
        inc ca+1
+       lda joy
        and #16
        bne _fire
        lda joy
        and #1
        beq +
        jsr ahead
+       lda joy
        and #2
        beq +
        jsr astern
+       lda ojoy        ; button up without stick: this byte goes
        and #16
        beq _done
        lda sel
        bne _done
        lda tset
        beq _done
        lda tgt
        sta q0
        lda tgt+1
        sta q0+1
        ldy #0
        tya
        sta (q0),y
        lda #2
        sta $d020
        sta shot
_done   lda joy
        sta ojoy
        lda shot
        beq +
        dec shot
        bne +
        lda #0
        sta $d020
+       rts
_fire   lda ojoy
        and #16
        bne +
        lda #0
        sta sel
+       lda joy
        and #1
        beq +
        inc sel
        lda cz+1
        cmp #250
        bcs +
        inc cz+1
+       lda joy
        and #2
        beq +
        inc sel
        lda cz+1
        cmp #12
        bcc +
        dec cz+1
+       jmp _done

; Move along the heading: velocity from the ray step table st, times 8.
ahead   lda ca+1        ; east = -st[a+64], south = -st[a]
        clc
        adc #64
        tax
        lda stlo,x
        eor #$ff
        sta t0_
        lda sthi,x
        eor #$ff
        ldx #cx
        jsr go_
        ldx ca+1
        lda stlo,x
        eor #$ff
        sta t0_
        lda sthi,x
        eor #$ff
        ldx #cy
        jmp go_
astern  lda ca+1
        clc
        adc #64
        tax
        lda stlo,x
        sta t0_
        lda sthi,x
        ldx #cx
        jsr go_
        ldx ca+1
        lda stlo,x
        sta t0_
        lda sthi,x
        ldx #cy
go_     sta t1_
        ldy #0
        asl a
        bcc +
        dey
+       sty q1
        ldy #3
-       asl t0_
        rol t1_
        rol q1
        dey
        bne -
        lda $00,x
        clc
        adc t0_
        sta $00,x
        lda $01,x
        adc t1_
        sta $01,x
        lda $02,x
        adc q1
        sta $02,x
        rts

; First stick movement: free flight. The song now loops bars 24..104.
takeit  lda bar         ; you fly, the song goes round
        cmp #112
        bcs _x
        lda #1
        sta free
        lda #104
        sta lastbar
        lda #24
        sta loopbar
        ldx #1
        stx $d015
        jsr clear
        ldx #39
-       lda msg1,x
        sta SCRA+800,x
        sta SCRB+800,x
        lda msg2,x
        sta SCRA+880,x
        sta SCRB+880,x
        dex
        bpl -
_x      rts
msg1    .text "you fly. fire+stick: height. space: back"
msg2    .text " fire: this byte is gone. really.       "
; Back to the story, only at the start of an even bar. kp = path + bar * 21.
back    lda free        ; back to the story, only at an even bar
        beq _x
        lda bar
        lsr a
        bcs _x
        lda row
        ora frame
        bne _x
        lda #0
        sta free
        sta wantb
        sta $d015
        lda #128
        sta lastbar
        lda #127
        sta loopbar
        lda bar         ; key = path + bar * 21
        sta t0_
        lda #0
        sta t1_
        sta q0
        sta q0+1
        ldx #21
-       lda q0
        clc
        adc t0_
        sta q0
        bcc +
        inc q0+1
+       dex
        bne -
        lda q0
        clc
        adc #<path
        sta kp
        lda q0+1
        adc #>path
        sta kp+1
        lda #1
        sta k32
        jsr clear
        lda #<caps
        sta cp
        lda #>caps
        sta cp+1
        lda #0
        sta tph
_x      rts

clear   ldx #39
        lda #64
-       sta SCRA+800,x
        sta SCRB+800,x
        sta SCRA+880,x
        sta SCRB+880,x
        dex
        bpl -
        rts

; Captions from build/story.asm: bar, row, line 1, 0, line 2, 0. Typed one letter
; every second frame. Each letter code (doubled) is also pushed into the 31 byte
; buffer "letters" in zero page, where you see it as towers.
; Words, one letter every second picture. Every letter also walks through zero page
words   lda free
        beq +
        rts
+       lda tph
        beq +
        jmp _type
+
        ldy #0
        lda (cp),y
        cmp #255
        beq _x
        cmp bar
        beq _row
        bcs _x
        lda bar
        cmp #255
        beq _x
        jmp _late
_row    iny
        lda row
        cmp (cp),y
        bcc _x
        jsr _next
        jsr _next
        jsr clear
        lda #1
        sta tph
        lda #0
        sta tcol
        rts
_late   jsr _next       ; too late for this one: skip its text
        jsr _next
        ldx #2
-       ldy #0
        lda (cp),y
        jsr _next
        cmp #0
        bne -
        dex
        bne -
        rts
_type   inc twait
        lda twait
        and #1
        beq +
        rts
+
-       ldy #0
        lda (cp),y
        jsr _next
        cmp #0
        beq _eol
        ldx tcol
        inc tcol
        ldy tph
        cpy #2
        beq +
        sta SCRA+800,x
        sta SCRB+800,x
        bne _z
+       sta SCRA+880,x
        sta SCRB+880,x
_z      cmp #64         ; spaces are free
        beq -
        ldx #30
-       ldy letters,x
        sty letters+1,x
        dex
        bpl -
        asl a           ; high enough to be seen
        sta letters
_x      rts
_eol    lda #0
        sta tcol
        inc tph
        lda tph
        cmp #3
        bne +
        lda #0
        sta tph
+       rts
_next   inc cp
        bne +
        inc cp+1
+       rts
        .include "build/story.asm"
        .cerror * > $4000, "mind too big ", *

* = $4000
        .include "build/tables.asm"  ; math tables, page aligned
        .cerror * > $6000
* = $6000
        .include "player.asm"
        .include "build/music.asm"
        .align 256
        .include "build/path.asm"
        .cerror * > FREE1*256, "way too long ", *  ; everything must end below the empty area
