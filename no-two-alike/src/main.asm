; ============================================================================
; no-two-alike/main.asm : the top file of the program and the "show" loop.
;
; Build: 64tass assembles this one file; it .includes irq.asm, player.asm,
; snow.asm and the generated build/*.asm/.inc files (see mk.sh).
;
; Who does what:
;  - main loop (this file): grows the crystal, lets it sing, shrinks it into a
;    sprite, melts it. It is slow work and runs outside the interrupt.
;  - irq.asm: music player, falling snow (sprite multiplexer), bells, keys, text.
;  - snow.asm: the cell automaton (one step = sstep, freeze = one new ice cell).
; The two sides talk through zero page: phase, vrow, sclk, tip, newtip, ...
; "phase" is owned by the interrupt (it follows the music), main only reads it.
;
; Memory map
;  $0400       colour matrix of the hires bitmap (high nibble = set pixels, low = clear)
;  $07f8       sprite pointers ($30-$3f = the 16 flakes at $0c00)
;  $0801       BASIC stub, boot code, rnd
;  $0c00       16 small flake sprites of 64 bytes (dots.bin, then replaced by grown ones)
;  $1000       main code and font
;  $2000       hires bitmap: village, crystal window, words
;  $3f40       buf, the sprite being built
;  $4000       irq, player, music, snow code, tables
;  $a000-$bbff crystal arrays U, T, SL, SH (RAM under BASIC ROM, ROM is off)
;  $bc00-$c4ff tables, freeze queue, song, colour ages
;  $ca00       lit-pixel count per character cell
; ============================================================================
; NO TWO ALIKE: snow crystals that grow by a carol, and then sing back
; Parameters of the player (see player.asm): 3 SIDs, 9 SID voices, 18 tracks
; (9 SID + 9 FM), 11 frames per row (one sixteenth), 12 rows per bar.
CITY    = 0                             ; 0: no "city" variable loop, fixed loop bar (used by preload)
NSID    = 3
NSV     = 9
NCH     = 18
SPEED   = 11
ROWS    = 12
; Each crystal array is 7 pages: 26 rows of 64 bytes (see snow.asm).
; work memory, not in the file
U       = $a000                         ; U: vapour of each cell, 8 bits, 1.0 = 256
T       = $a700                         ; T: 0 = air, 1 = next to ice (collects water), 2 = ice
SL      = $ae00                         ; SL/SH: 16 bit water collected by a boundary cell
SH      = $b500
tgl     = $bc00                         ; tgl/tgh: precomputed t/6 + gamma for every t 0..255 (setair)
tgh     = $bd00
quq     = $be00                         ; freeze queue: q of each new ice cell (256 entry ring)
qur     = $bf00                         ; freeze queue: r
quk     = $c000                         ; freeze queue: kind of air (dense or open dots)
hist    = $c100                         ; histogram of lit pixels per cell (count / shape)
song    = $c180                         ; the flake's own song: one note (1..12, 0 = none) per ring
; age sits at $c400 on purpose: "ora #$c0" on a $04xx screen address gives $c4xx.
age     = $c400                 ; same place in the page as the colours at $0400
cnt     = $ca00                         ; 21 rows x 24 cells: lit pixel count of each character cell
; main program
; Zero page of the main program ($40-$6f)
qx      = $40                           ; cell position on screen, x (pixels from centre)
qy      = $41                           ; y (line table index)
qout    = $42                           ; read index of the freeze queue (snow's qin is the write index)
g0      = $44                           ; pointers: bitmap lines below (g0,g2) and above (g1,g3) the centre
g1      = $46
g2      = $48
g3      = $4a
s0      = $4c                           ; pointers: screen colour rows
s1      = $4e
a0      = $50                           ; pointers: colour age rows (screen address | $c000)
a1      = $52
bit_    = $54                           ; current pixel bit mask
full    = $55                           ; 1: plot 2x2 block, 0: plot a diagonal pair (from the air's "kind")
lastt   = $56                   ; last clock seen
airs    = $57
maxr    = $58
frow    = $59                   ; row of the fading
crow    = $5a                   ; row of the counting  ; row being counted
rr      = $5b                           ; r of the cell being worked on
xx      = $5c
prev    = $5d
want    = $5e
kk      = $5f
di      = $60
lit     = $61
flno    = $62                   ; flakes so far, binary, two bytes  ; number of the next flake shown in the snow, 16 bit
slot    = $64                           ; NOTE: only ever zero (cleared at boot, never written)
lring   = $65                           ; last ring that was lit while singing
num     = $66
qr      = $67
cq      = $68                           ; q of the cell being worked on
cr_     = $69                           ; r of that cell
; Zero page of the interrupt ($70-$95)
; interrupt
ia      = $70                           ; A, X, Y saved by the irq (stored in zp, no stack)
ix      = $71
iy      = $72
phase   = $73                   ; 0 night, 1 it grows, 2 it sings
vrow    = $74                   ; row in the verse or ring
sclk    = $75                   ; three frames a tick  ; divider: 3 frames = 1 "tick" (sclk)
scl3    = $76
aircnt  = $77
airi    = $78                           ; index 0..7 of the current air
off     = $79                           ; rotation of the air table, different for every flake
newtip  = $7a                           ; set by main when the crystal grew outwards: the irq rings a bell
newside = $7b
cp      = $7c
keyo    = $7d                           ; offset of the current chord in the chot table
keyh    = $7e                           ; bit mask of keys 1-8 held down
pass    = $7f                           ; rows left during which a pressed key decides the air
mt      = $80                           ; 0 on the first time through, 1 after the song looped
msb     = $81                           ; scratch of the sprite multiplexer: line A
sy      = $82                           ; collected $d010 bits
seed    = $83
pend    = $85                           ; 16 bit random generator state
capi    = $86
capw    = $87                           ; caption to show next (index+1, 0 = none)
capp    = $88                           ; characters of the caption still to draw
frc     = $8a                           ; pointer to the caption text
seen0   = $8b                           ; frame counter
tpt     = $8c
sing    = $8e                   ; 1 = the song is ready
idk     = $8f
d2      = $90

; BASIC line "2026 SYS2064": link pointer, line number, token $9e = SYS.
        * = $0801
        .word _e
        .word 2026
        .byte $9e
        .text "2064"
        .byte 0
_e      .word 0
; ---------------------------------------------------------------- boot
; Takes the whole machine: interrupts off, CIA irqs off, ROMs banked out,
; then copies colours, clears arrays and zero page, sets up VIC and vectors.
        * = $0810
boot    sei
        lda #$7f                        ; $7f: disable all CIA1 interrupt sources
        sta $dc0d
        sta $dd0d                       ; same for CIA2 (NMI)
        lda $dc0d                       ; reading $dc0d clears a pending CIA1 interrupt
        lda #0
        sta $d011                       ; VIC control 1 = 0: screen off while loading tables
        sta $d020
        sta $d021
        sta $d015
        sta $d01a                       ; $d01a: VIC interrupt mask, off for now
        lda #$35                        ; $01 = $35: I/O visible, BASIC and KERNAL ROM off, so $a000/$fffe are RAM
        sta $01
        lda #$ff
        sta $dc02                       ; CIA1 port A = output (keyboard matrix rows, $dc00)
        lda #0
        sta $dc03                       ; port B = input (columns, $dc01)
        ldx #0
; 1000 bytes of colour for the village, and clear age ($c400) and song.
-       lda colours,x
        sta $0400,x
        lda colours+250,x
        sta $0400+250,x
        lda colours+500,x
        sta $0400+500,x
        lda colours+750,x
        sta $0400+750,x
        lda #0
        sta age,x
        sta age+$100,x
        sta age+$200,x
        sta age+$300,x
        sta song,x
        inx
        bne -
        ldx #$20
        txa
        lda #0
; Clear zero page $20-$fa (includes snow.asm's and the player's variables).
-       sta $00,x
        inx
        cpx #$fb
        bne -
; Seed from CIA timer A and the raster line; ora #1 so it is never zero.
        lda $dc04
        eor $d012
        ora #1
        sta seed
        lda #$7b
        sta seed+1
        jsr p_init                      ; player and FM chip
        ldx #15
; Start values of the 16 falling flakes (positions, sway phase and speed, colour).
-       lda fx0l,x
        sta xbl,x
        lda fx0h,x
        sta xbh,x
        lda ph0,x
        sta phh,x
        lda phs0,x
        sta phs,x
        lda fc0,x
        sta fcol,x
        txa
        clc
        adc #$30                        ; sprite pointer $30 + n = $0c00 + n*64
        sta fptr,x
        lda #0
        sta fage,x
        dex
        bpl -
        ldx #7
; Vertical state of the 8 hardware sprites (each carries two flakes).
-       lda fy0,x
        sta fyh,x
        lda spd0,x
        sta spd,x
        dex
        bpl -
        lda #$ff
        sta $d015                       ; all 8 sprites on
        sta $d01b               ; snow falls behind everything that is lit  ; $d01b sprite priority: behind set bitmap pixels
        lda #0
        sta $d017                       ; $d017: no Y expand
        sta $d01c                       ; $d01c: no multicolour
        sta $d01d                       ; $d01d: no X expand
        lda #$18
        sta $d018                       ; $d018: screen at $0400, bitmap at $2000
        lda #8
        sta $d016                       ; $d016: 40 columns, hires, XSCROLL 0
        lda $dd00
        ora #3
        sta $dd00                       ; CIA2 port A bits 0-1 = 11: VIC bank 0 ($0000-$3fff)
; Vectors in RAM (KERNAL is banked out): IRQ $fffe, NMI $fffa.
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #251
        sta $d012                       ; first raster interrupt at line 251 (lower border)
        lda #$3b                        ; $d011: bitmap mode, screen on, 25 rows, YSCROLL 3, raster bit 8 = 0
        sta $d011
        lda #1
        sta $d01a                       ; enable raster interrupt
        sta $d019                       ; acknowledge anything pending
        cli
        jmp main
nmi     rti                             ; RESTORE key does nothing

; rnd: 16 bit Galois LFSR (taps $b4 on the high byte). Returns A = lo eor hi.
; Used by both the main loop and the irq; a clash only changes the randomness.
rnd     lsr seed+1
        ror seed
        bcc +
        lda seed+1
        eor #$b4
        sta seed+1
+       lda seed
        eor seed+1
        rts
        .cerror * > $0c00               ; boot code must not reach the sprites

        * = $0c00
        .binary "build/dots.bin"        ; 16 sprites of falling snow (made by tabs.py)
        * = $1000

; ---------------------------------------------------------------- the show
; One turn of "main" is one verse: wait for the verse to start (phase 1),
; grow (_step), build the song (_done), light the rings (_sing), then
; shrink, send the flake into the sky and melt (_end).
; ---------------------------------------------------------------- the show
main    lda phase                       ; phase is set by the interrupt from the music position
        cmp #1
        beq grow
        jsr idle
        jmp main
; New seed: CIA timer, old seed and $d41b (SID voice 3 oscillator read back).
grow    lda $dc04
        eor seed
        eor $d41b
        bne +
        lda #1
+       sta seed
        jsr rnd
        and #7                          ; off: which note of the tune gets which air, per flake
        sta off
        jsr rnd
        and #3                          ; carry is random after rnd, so margin = 5..9
        adc #5
        sta margin                      ; how far ahead of the ice tips the air is simulated
        jsr rnd
        and #7
        tay
        jsr air                         ; set vapour (beta) and gain (gamma) of a random first air
        lda aircnt
        sta airs
        lda #0
        sta qout
        sta maxr
        sta newtip
        sta newside
        sta sing                        ; song not ready yet
        jsr sstart                      ; fresh crystal: all vapour, one cell of ice
; Growth: one automaton step per tick at most. The interrupt increments
; aircnt on every melody note (and key press); then the air changes here.
_step   jsr idle                ; one tick
        lda phase
        cmp #1
        bne _done
        lda vrow                        ; vrow 0..143 = row within the 12 bar verse
        cmp #143
        bcs _done
        lda aircnt
        cmp airs
        beq +
        sta airs
        ldy airi
        jsr air
+       lda tip                         ; tip = largest ring (q+r) that has ice
        cmp #RR                         ; RR = 47: the crystal has reached the edge of its area
        bcs +
        pha
        jsr sstep                       ; the automaton step (snow.asm), about 17500 cycles
        pla
        cmp tip
        beq +
        lda tip                         ; grew outwards: ask for a bell
        sta newtip
+       jsr drawq                       ; draw the cells that froze in this step
        jmp _step
; Verse over: draw the rest, derive the song from the shape.
_done   jsr drawq
        jsr mksong
        lda #1
        sta sing
; Clear the histogram (128 bytes) and restart the cell count.
        ldx #$7f
        lda #0
        sta crow
-       sta hist,x
        dex
        bpl -
        lda #$ff
        sta lring                       ; $ff = no ring lit yet
; Singing: the interrupt plays song[vrow]; here the same ring is lit.
; Meanwhile count() analyses one character row per tick (21 rows).
_sing   jsr idle
        lda phase
        cmp #2
        beq +
        lda lring
        cmp #$ff                ; the last row of the verse is still on
        beq _sing
        bne _end
+
        lda vrow
        cmp lring
        beq +
        sta lring
        jsr light
+       lda crow
        cmp #21
        bcs +
        jsr count
        inc crow
+       lda vrow                        ; 40 of 48 rows sung and all rows counted: go on
        cmp #40
        bcc _sing
        lda crow
        cmp #21
        bcc _sing
; Turn the histogram into a 24x21 sprite, hand it to a falling flake, melt.
_end    jsr shape
        jsr takeoff
        jsr melt
        jmp main

; ---------------------------------------------------------------- idle
; Wait for the next tick (3 frames), then age the colours of 3 of the 21
; character rows of the crystal. Every call therefore fades one seventh.
; Wait for the next tick, let the glow fade a little
idle    lda sclk
        cmp lastt
        beq idle                        ; sclk is incremented by the irq; equal = no new tick yet
        inc lastt               ; late ticks are made up for  ; count one tick, so a slow step is caught up afterwards
        ldx #3
_r      stx idk
        ldx frow
        lda srl,x                       ; screen address of this row (column 8)
        sta s0
        sta a0
        lda srh,x
        sta s0+1
        ora #$c0                        ; same address | $c000 = its age byte in $c4xx
        sta a0+1
        ldy #23                         ; 24 cells wide
_c      lda (a0),y
        beq +                           ; age 0: nothing to do
        sec
        sbc #1
        sta (a0),y
        tax
        lda agecol,x                    ; age -> colour: white, then cyan, then light blue
        sta (s0),y
+       dey
        bpl _c
        ldx frow
        inx
        cpx #21
        bcc +
        ldx #0
+       stx frow
        ldx idk
        dex
        bne _r
        rts
; Colour by age 0..6 (high nibble = colour of set pixels, low = black background).
agecol  .byte $e0,$e0,$30,$30,$30,$10,$10
HOT     = 6                             ; age of a freshly frozen cell

; air(Y = 0..7): choose one of the 8 airs. kind = dot pattern, A = beta,
; X/Y = gamma low/high; then setair (snow.asm) builds the tables.
air     lda airk,y
        sta kind
        lda airb,y
        ldx airl,y
        pha
        lda airh,y
        tay
        pla
        jmp setair

; drawq: draw every cell that freeze() queued since last time.
; Queue entry: quq = q, qur = r, quk = kind. qin is the writer, qout the reader.
; Draw what froze
drawq   ldx qout
        cpx qin
        beq _x
        lda quk,x
        eor #1                          ; full = not kind
        sta full
        lda qur,x                       ; a new largest r: the side branches grew, ring the second bell
        cmp maxr
        bcc +
        beq +
        sta maxr
        sta newside
+       sta cr_
        lda quq,x
        sta cq
        inc qout
        jsr twelve
        jmp drawq
_x      rts

; twelve: the crystal is six-fold and mirrored, so only 1/12 is simulated.
; Hex cell (q, r), 60 degree axes: screen x = 2q + r, y = r*1.732 (ytab).
; The three rotations are drawn here, quad mirrors each four ways.
; Cell cq, cr_ in all twelve places
twelve  lda cr_                 ; 2q + r, r  ; first: (2q + r, Y[r])
        tax
        lda ytab,x
        sta qy
        lda cq
        asl a
        clc
        adc cr_
        sta qx
        jsr quad
        lda cr_                 ; q + 2r, q  ; second: (q + 2r, Y[q])
        asl a
        clc
        adc cq
        sta qx
        ldx cq
        lda ytab,x
        sta qy
        jsr quad
        lda cq                  ; q - r, q + r  ; third: (q - r, Y[q + r]); falls through into quad
        sec
        sbc cr_
        sta qx
        lda cq
        clc
        adc cr_
        tax
        lda ytab,x
        sta qy
; quad: draw one point (qx, qy) and its three mirror images.
; g0/g1 = bitmap line qy below / above the centre, g2/g3 = the line after it.
; nrl/nul = line address tables (tabs.py), column 8 already added.
quad    ldy qy
        lda nrl,y
        sta g0
        lda nrh,y
        sta g0+1
        lda nul,y
        sta g1
        lda nuh,y
        sta g1+1
        lda nrl+1,y
        sta g2
        lda nrh+1,y
        sta g2+1
        lda nul+1,y
        sta g3
        lda nuh+1,y
        sta g3+1
; dots: column x right of the centre (pcr = byte offset, pbr = bit) and the
; mirrored column left (pcl/pbl), on two bitmap lines at once.
dots    .macro pa, pb           ; column X, right and left
        ldy pcr,x
        lda pbr,x
        sta bit_
        ora (\pa),y
        sta (\pa),y
        lda bit_
        ora (\pb),y
        sta (\pb),y
        ldy pcl,x
        lda pbl,x
        sta bit_
        ora (\pa),y
        sta (\pa),y
        lda bit_
        ora (\pb),y
        sta (\pb),y
        .endm
        ldx qx
        #dots g0, g1                    ; a 2x2 block when full, else a diagonal pair (open, lighter ice)
        lda full
        beq +
        #dots g2, g3
+       inx
        #dots g2, g3
        lda full
        beq glow
        #dots g0, g1
; glow: the four character cells around the point become white (colour $10)
; and get age HOT in the parallel age array; idle() fades them again.
; Four character cells become hot
glow    ldy qy
        lda gsl,y
        sta s0
        sta a0
        lda gsh,y
        sta s0+1
        ora #$c0
        sta a0+1
        lda gtl,y
        sta s1
        sta a1
        lda gth,y
        sta s1+1
        ora #$c0
        sta a1+1
        ldx qx
        ldy ccr,x                       ; column of the right hand cell
        lda #$10
        sta (s0),y
        sta (s1),y
        lda #HOT
        sta (a0),y
        sta (a1),y
        ldy ccl,x                       ; column of the left hand cell
        sta (a0),y
        sta (a1),y
        lda #$10
        sta (s0),y
        sta (s1),y
        rts

; cell(A = ring q+r, X = row r): tpt = address in T. Column x = q - r =
; ring - 2r. Returns carry clear if that would be negative (r > q).
; tpt = cell at row X, ring A. Carry clear: there is none
cell    sta xx
        txa
        asl a
        eor #$ff
        sec                             ; A = ring - 2r  (2r eor $ff, plus carry 1, = negation)
        adc xx
        bcc +
        clc
        adc rowl,x
        sta tpt
        lda rowh,x
        adc #>T
        sta tpt+1
        sec
+       rts

; light(A = ring): walk the ring; every ice cell on it glows again, in all
; places (no pixels are set, only colour and age).
; Ring A lights up
light   sta d2
        ldx #0
        stx rr
_l      lda d2
        ldx rr
        jsr cell
        bcc _x
        ldy #0
        lda (tpt),y
        cmp #2                          ; 2 = ice
        bne _n
        lda d2
        sec
        sbc rr
        sta cq                  ; q = ring - r
        lda rr
        tax
        lda ytab,x
        sta qy
        lda cq
        asl a
        clc
        adc rr
        sta qx
        jsr glow
        lda rr
        asl a
        clc
        adc cq
        sta qx
        ldx cq
        lda ytab,x
        sta qy
        jsr glow
        lda cq
        sec
        sbc rr
        sta qx
        ldx d2
        lda ytab,x
        sta qy
        jsr glow
_n      inc rr
        bne _l
_x      rts

; mksong: the flake's melody. For each of 48 rings, search from the diagonal
; (r = ring/2) downwards for the first ice cell: that r is how far the
; branches reach sideways. Note = r/2 (max 11) + 1; a repeat of the previous
; value or an empty ring is a rest (0). The irq maps 1..12 to chord tones.
; The song: how far the branches reach on every ring
mksong  lda #$ff
        sta prev
        lda #0
        sta kk
_ring   lda kk                          ; highest possible r on ring kk
        lsr a
        sta rr
_r      ldx rr
        lda kk
        jsr cell
        ldy #0
        lda (tpt),y
        cmp #2
        beq _hit
        dec rr
        bpl _r
        lda #0                  ; past the tips
        beq _put
_hit    lda rr
        lsr a
        cmp #11
        bcc +
        lda #11
+       cmp prev
        bne +
        lda #0
        beq _put
+       sta prev
        clc
        adc #1
_put    ldx kk
        sta song,x
        inc kk
        lda kk
        cmp #48
        bcc _ring
        rts

; count: lit pixels (0..64) of each of the 24 character cells of row crow,
; by table popcount of the 8 bitmap bytes. Stored in cnt and in hist[].
; Lit points in every character cell of row crow
count   ldx crow
        lda brl,x
        sta g0
        lda brh,x
        sta g0+1
        lda cnl,x
        sta g1
        lda cnh,x
        sta g1+1
        lda #0
        sta xx
_c      ldy #7
        lda #0
        sta num
_b      lda (g0),y
        beq +
        tax
        lda pop,x
        clc
        adc num
        sta num
+       dey
        bpl _b
        ldy xx
        lda num
        sta (g1),y
        tax
        inc hist,x                      ; histogram of cell values
        lda g0
        clc
        adc #8
        sta g0
        bcc +
        inc g0+1
+       inc xx
        lda xx
        cmp #24
        bcc _c
        rts

; shape: choose the threshold so that about the 110 fullest cells remain,
; then build a 24x21 one-bit sprite in buf: one character cell = one pixel.
; Eight times smaller: the 110 fullest cells become a sprite
; Walk the histogram from 64 (full cell) downwards until 110 cells.
shape   ldx #64
        lda #0
-       clc
        adc hist,x
        cmp #110
        bcs +
        dex
        bne -
        inx
+       stx want                        ; want = smallest count that becomes a pixel
; NOTE: slot is always 0 and g2 is not used by this routine.
        ldx slot
        lda shl_,x
        sta g2
        lda shh_,x
        sta g2+1
        lda #0
        sta rr
        sta di
_r      ldx rr
        lda cnl,x
        sta g1
        lda cnh,x
        sta g1+1
        ldy #0
_c      lda (g1),y
        cmp want                        ; carry = cnt >= want
        rol num                         ; shift it into the sprite byte
        iny
        tya
        and #7
        bne _c                          ; 8 pixels collected
        sty xx
        ldy di
        lda num
        sta buf,y
        inc di
        ldy xx
        cpy #24                         ; 24 cells per row
        bcc _c
        inc rr
        lda rr
        cmp #21
        bcc _r
        rts

; takeoff: pick the falling flake that will reach the middle soonest (of
; those not replaced recently), wait until it is there, then swap in the new
; shape and number. Each hardware sprite shows two flakes, the second one
; 128 lines apart (y eor $80).
; A flake of the night that passes the middle takes the new shape
takeoff ldx #0
        lda #255
        sta want
        stx kk
_l      txa
        and #7
        tay
        lda fyh,y
        sta xx
        txa
        and #8
        beq +
        lda xx
        eor #$80
        sta xx
+       lda #122                        ; 122 = raster line of the screen middle
        sec
        sbc xx                  ; still to fall
        cmp want
        bcs +
        ldy fage,x              ; the newest eight stay  ; fage != 0: one of the newest eight flakes, keep it
        bne +
        sta want
        stx kk
+       inx
        cpx #16
        bcc _l
_w      ldx kk
        txa
        and #7
        tay
        lda fyh,y
        cpx #8
        bcc +
        eor #$80
+       sec
        sbc #122
        cmp #8                          ; within 8 lines below the middle: go
        bcc _go
        jsr idle
; A new verse that already grows for 6 rows cannot wait: take it anyway.
        lda phase
        cmp #1
        bne _w
        lda vrow
        cmp #6
        bcc _w
_go     ldx #15                 ; everything gets older
-       lda fage,x
        beq +
        dec fage,x
+       dex
        bpl -
        ldx kk
        lda #8                          ; 8 flakes must come after it before it may be replaced
        sta fage,x
        sei                             ; irq off: it moves and displays these values
        ldy phh,x
        lda #172
        sec                             ; x base = 172 - sway, so the flake appears exactly in the middle
        sbc sway,y
        sta xbl,x
        lda #0
        sta xbh,x
        lda #1
        sta fcol,x                      ; white
        ldy kk
        lda shl_,y
        sta g2
        lda shh_,y
        sta g2+1
; copy the 63 sprite bytes
        ldy #62
-       lda buf,y
        sta (g2),y
        dey
        bpl -
        cli
        inc flno
        bne +
        inc flno+1
+
; number: print flno as 4 decimal digits, row 24 columns 34-37.
; Repeated 16 bit division by 10 (remainder in A); glyph = font index.
; Number in the snow, four digits
number  lda flno
        sta g0
        lda flno+1
        sta g0+1
        ldx #3
_d      ldy #0                  ; divide by ten
        lda #0
        ldy #16
-       asl g0
        rol g0+1
        rol a
        cmp #10
        bcc +
        sbc #10
        inc g0
+       dey
        bne -
        stx kk
        ora #$10                        ; '0' is font index 16 (ASCII $30 - 32)
        jsr glyph
        ldx kk
        lda numl,x
        sta g1
        lda #>NUMA
        sta g1+1
        ldy #7
-       lda (g2),y
        eor #$ff                        ; inverted: the letters are the dark background colour in white snow
        sta (g1),y
        dey
        bpl -
        ldx kk
        lda #$1c                        ; colour byte: white on grey
        sta $0400+24*40+34,x
        dex
        bpl _d
        rts
NUMA    = $2000+24*320+34*8             ; bitmap address of row 24, column 34
        .cerror (>NUMA) != (>(NUMA+31))
numl    .byte <NUMA,<NUMA+8,<NUMA+16,<NUMA+24
; glyph(A = ASCII - 32): g2 = address of its 8 bytes in font.
glyph   sta g2                  ; A = character - 32
        lda #0
        sta g2+1
        asl g2
        rol g2+1
        asl g2
        rol g2+1
        asl g2
        rol g2+1
        lda g2
        clc
        adc #<font
        sta g2
        lda g2+1
        adc #>font
        sta g2+1
        rts
shl_    .byte <($0c00+range(16)*64)     ; addresses of the 16 flake sprites
shh_    .byte >($0c00+range(16)*64)

; melt: 8 passes over the crystal window; each pass removes one bit (from a
; dithered pattern, table dis) of every byte. hexlo/hexhi = first and last
; character column of the crystal in each row (scene.py).
; The crystal goes, an eighth of its points at a time
melt    lda #0
        sta kk
_p      lda #0
        sta rr
_r      ldx rr
        lda hexlo,x
        sta xx
        lda brl,x
        sta g0
        lda brh,x
        sta g0+1
        lda xx
        sec
        sbc #8
        asl a
        asl a
        asl a
        clc
        adc g0
        sta g0
        bcc +
        inc g0+1
+
; pattern phase of the cell: 5*column + row + pass, modulo 8, times 8
_c      lda xx                  ; phase of this cell
        asl a
        asl a
        adc xx
        adc rr
        adc kk
        and #7
        asl a
        asl a
        asl a
        tax
        ldy #7
-       lda (g0),y
        beq +
        and dis,x                       ; dis: one mask per line, clearing one bit
        sta (g0),y
+       inx
        dey
        bpl -
        lda g0
        clc
        adc #8
        sta g0
        bcc +
        inc g0+1
+       lda xx
        inc xx
        ldx rr
        cmp hexhi,x
        bcc _c
        inc rr
        lda rr
        cmp #21
        bcc _r
        jsr idle                        ; one tick per pass
        inc kk
        lda kk
        cmp #8
        bcc _p
        rts
        .cerror * > $2000               ; main code must stay below the bitmap

        * = $2000
        .binary "build/scene_b.bin"     ; village bitmap (scene.py), 8000 bytes
buf     .fill 63                        ; sprite workspace at $3f40

; Everything else from $4000 up.
        * = $4000
        .include "irq.asm"
        .include "player.asm"
        .include "build/music.asm"
        .include "snow.asm"
        .include "build/tabs.asm"
        .include "build/hex.inc"
        .include "build/win.inc"
font    .binary "font.bin"              ; 8x8 font, ASCII 32 and up
colours .binary "build/scene_c.bin"     ; the village colours, copied to $0400 at boot
end_
        .cerror * > $a000               ; must end below the crystal arrays
