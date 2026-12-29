; ============================================================================
; mockingbird/main.asm : the whole program. 64tass includes the generated
; build/sky.inc, stars.inc, song.asm, song2.asm, scene.bin, spr.bin.
;
; Sound: nothing is synthesised here. A sound is a list of "register
; pictures", 18 bytes per frame, learned on a PC (practise.c, learn.py). The
; two birds are one routine (singer) playing such lists on SID 1 ($d400) and
; SID 3 ($d440), with pitch and speed independent. SID 2 ($d420) and FM play
; a hand written register stream (routine "second").
;
; One picture: for voice 0..2: freq lo, freq hi, pulse width (top 8 of 12
; bits), control without gate, sustain ($x0); then $d416, $d417, $d418.
;
; Memory (VIC bank 1, $4000-$7fff)
;   $0801  code, events, text, tables, font
;   $5400  sprites (pointer $50 and up)
;   $5c00  screen (colour matrix)
;   $6000  bitmap
;   $8000  second chip stream and the sound pictures
; ============================================================================
; MOCKINGBIRD: a bird on a wire sings what it heard in the room. All sounds are register pictures that the board learned by ear
        .cpu "6502"
BM      = $6000                         ; bitmap
SCR     = $5c00                         ; screen for bitmap colours; sprite pointers at SCR+$3f8
SPR     = $5400
WYs     = WY+50                 ; the wire on the screen of sprites
; zero page
p0      = $02                           ; scratch pointers (used by irq and, saved/restored, by main)
p1      = $04
p2      = $06                   ; events of what is shown  ; next "what is seen" event
p3      = $08                   ; stream for the second chip and FM  ; next stream record for SID 2 and FM
tl      = $0a                   ; time in pictures  ; frame counter, 16 bit
th      = $0b
wait_   = $0c                   ; pictures until the next part of the stream
capn    = $0d                   ; caption to draw, 255 none
skyn    = $0e
skyr    = $0f                   ; row of the sky to change
stage   = $10                           ; non zero: start the show again
icon    = $11                           ; picture of the thought icon, 255 none
sing    = $12                           ; 1: beak open
open_   = $13
far_    = $14
ani     = $15                           ; frame counter for the bobbing icon
tmp     = $16
tmp2    = $17                           ; scratch of the interrupt
m0      = $18                   ; product  ; product of times
m1      = $19
m2      = $1a
rat     = $1b                           ; pitch ratio being applied
b0      = $1c                           ; pointer scratch
b1      = $1d
again   = $1e
mt      = $54                   ; for the main loop only
mt2     = $55
pp      = $20                   ; events of the two singers
; per singer: X = 0 or 16 selects the block
; for each of the two singers, 16 bytes
v       = $30
v_on    = v+0
v_bl    = v+1                   ; where its sound begins
v_bh    = v+2
v_pl    = v+3                   ; position, 8 bits after the point
v_ph    = v+4
v_st    = v+5                   ; step, 64 = one picture
v_end   = v+6                           ; end position in pictures
v_rat   = v+7                   ; pitch, 128 = as learned
v_vol   = v+8
v_old   = v+9                   ; to v+11, loudness of each voice  ; last sustain of voices 0-2, to see "louder"
v_big   = v+12

; BASIC line "2026 SYS2061"
* = $0801                               ; largest sustain this frame (drives beak and hop)
        .word +, 2026
        .byte $9e
        .text "2061"
        .byte 0
+       .word 0
boot    sei
        cld
        ldx #$ff                        ; stack top
        txs
        lda #$7f                        ; disable CIA interrupts and acknowledge
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$35                        ; $01 = $35: I/O, no ROMs
        sta $01
        lda #0                          ; screen off
        sta $d011
        sta $d020
        sta $d021
        sta $d015
        lda #2                  ; $4000-$7fff  ; CIA2: VIC bank 1
        sta $dd00
        lda #$78                        ; $d018: screen $5c00, bitmap $6000
        sta $d018
        lda #8
        sta $d016
        jsr start                       ; clear, init chips, pointers, draw first picture
; IRQ and NMI vectors in RAM
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<rti_
        sta $fffa
        lda #>rti_
        sta $fffb
        lda #250                        ; raster line 250
        sta $d012
        lda #$3b                        ; $3b: bitmap mode, screen on
        sta $d011
        lda #1                          ; enable raster interrupt
        sta $d01a
        asl $d019                       ; acknowledge (read-modify-write writes a 1 back)
        cli
; Main loop: only slow drawing. "again" restarts, "capn" asks for a caption,
; skyr < 21 means a sky change is in progress (one row per turn).
main    lda again
        beq +
        sei
        jsr start
        asl $d019
        cli
+       lda capn
        bmi +
        jsr caption
+       lda skyr
        cmp #21
        bcs main
        jsr skyrow
        inc skyr
        jmp main
rti_    rti                             ; NMI: ignore

; start: everything back to the first frame (also used for the repeat).
start   ldx #2                          ; clear zero page $02-$5f
        lda #0
-       sta 0,x
        inx
        cpx #$60
        bne -
        ldx #24                         ; silence the three SIDs
-       sta $d400,x
        sta $d420,x
        sta $d440,x
        dex
        bpl -
; FM setup: register,value pairs from song.py, with a pause after each
        ldx #0
_f      lda fmi,x
        beq +
        ldy fmi+1,x
        jsr fmw
        ldy #8
-       dey
        bne -
        inx
        inx
        bne _f
+       lda #255                        ; no caption / no icon / not open
        sta capn
        sta icon
        sta open_
        lda #<ev0                       ; event lists of the two singers
        sta pp
        lda #>ev0
        sta pp+1
        lda #<ev1
        sta pp+2
        lda #>ev1
        sta pp+3
        lda #<shown                     ; screen events
        sta p2
        lda #>shown
        sta p2+1
        lda #<stream                    ; stream for SID 2 and FM
        sta p3
        lda #>stream
        sta p3+1
        ldy #0
        lda (p3),y
        sta wait_
; text area: rows 21-24 white on black, bitmap rows 22-24 cleared
        ldx #0                  ; last lines white on black
-       lda #$10
        sta SCR+21*40,x                 ; colour byte: white on black
        lda #0
        sta BM+22*320,x
        sta BM+23*320,x
        sta BM+24*320,x
        sta BM+22*320+64,x
        sta BM+23*320+64,x
        sta BM+24*320+64,x
        inx
        cpx #160
        bcc -
-       lda #0                          ; rest of the three 320 byte lines
        sta BM+22*320,x
        sta BM+23*320,x
        sta BM+24*320,x
        sta BM+22*320+64,x
        sta BM+23*320+64,x
        sta BM+24*320+64,x
        inx
        bne -
; put every star back: its dot in the bitmap, kind 2 in the kinds map
        ldx #NSTAR-1            ; stars back
_s      jsr starp
        ldy #7
        lda #0
-       sta (p0),y
        dey
        bpl -
        ldy sy,x
        lda sdot,x
        sta (p0),y
        lda #2
        ldy #0                          ; kind 2 = star
        sta (p1),y
        dex
        bpl _s
        lda #0
        sta stage
; draw all 21 sky rows of stage 0
-       jsr skyrow
        inc skyr
        lda skyr
        cmp #21
        bne -
        lda #0
        sta $d025                       ; $d025 multicolour 0: black
        lda #1
        sta $d026                       ; $d026 multicolour 1: white
        lda #%00011110
        sta $d01c                       ; sprites 1-4 multicolour (the bird's body)
        lda #0
        sta $d017                       ; no expansion, sprites in front
        sta $d01d
        sta $d01b
        lda #%01000000
        sta $d010                       ; sprite 6 (far bird) right of x = 255
        ldx #7
-       lda spc,x
        sta $d027,x
        dex
        bpl -
        ldx #15                         ; positions of all 8 sprites
-       lda spx,x
        sta $d000,x
        dex
        bpl -
        lda #%01011111                  ; sprite 5 (icon) off for now
        sta $d015
        jmp frames_                     ; set sprite pointers
BX      = 88                            ; bird position: x, and y so the feet sit on the wire
BY      = WYs-41
; beak, four of the bird, icon, far bird
spx     .byte BX+41,BY, BX,BY, BX+24,BY, BX,BY+21, BX+24,BY+21, BX+62,BY-26, 44,WYs-13, 0,0  ; x,y of sprites 0..7
spc     .byte 8,12,12,12,12,7,0,0       ; sprite colours
; starp(X = star): p0 = its bitmap cell, p1 = its entry in "kinds"
starp   lda sbl,x
        sta p0
        lda sbh,x
        clc
        adc #>BM
        sta p0+1
        lda skl,x
        sta p1
        lda skh,x
        clc
        adc #>kinds
        sta p1+1
        rts

; skyrow: recolour character row skyr for the current stage. Each cell has a
; "kind" (plain sky, silhouette, star, roof, lit window, text); skyt gives
; the colour byte per stage, row and kind. At row 0 stars whose stage has
; come are first painted over with a plain dithered cell.
; ---- one row of the sky in the colours of this stage ----
skyrow  lda skyr
        bne _go
        ldx #NSTAR-1            ; stars whose time has come
_s      lda sst,x
        cmp stage
        bne _n
        jsr starp
        lda snl,x
        sta p1
        lda snh,x
        clc
        adc #>BM
        sta p1+1
        ldy #7                          ; copy the 8 bitmap bytes of a plain cell of the same row
-       lda (p1),y
        sta (p0),y
        dey
        bpl -
        jsr starp
        lda #0                          ; ... and make its kind 0
        tay
        sta (p1),y
_n      dex
        bpl _s
; b0/b1 = skyt + 128 * stage (105 used bytes + 23 filler)
_go     lda stage               ; 105 bytes a stage
        asl a
        asl a
        asl a
        asl a
        asl a
        asl a
        asl a                   ; 128 x
        sta mt
        lda stage
        lsr a
        sta mt2
        lda #<skyt
        clc
        adc mt
        sta b0
        lda #>skyt
        adc mt2
        sta b1
; five[k] = colour byte of kind k in this row
        ldx #0                  ; five kinds
_k      txa
        tay
        lda mul21,y
        clc
        adc skyr
        tay
        lda (b0),y                      ; table is kind after kind, 21 rows each
        sta five,x
        inx
        cpx #5
        bne _k
        ldx skyr
        lda rowl,x
        sta p0
        sta p1
        lda rowh,x
        clc
        adc #>SCR
        sta p0+1
        lda rowh,x
        clc
        adc #>kinds                     ; kinds+row*40 (kinds is page aligned)
        sta p1+1
        ldy #39
-       lda (p1),y                      ; kind of the cell -> colour byte
        tax
        lda five,x
        sta (p0),y
        dey
        bpl -
        rts
mul21   .byte 0,21,42,63,84             ; kind * 21
five    .byte 0,0,0,0,0
rowl    .for i := 0, i < 25, i += 1
        .byte <(i*40)
        .endfor
rowh    .for i := 0, i < 25, i += 1
        .byte >(i*40)
        .endfor

; caption: text number capn, centred on bitmap row 23 (pixels, so the other
; columns are cleared with spaces).
; ---- a line of text in the middle ----
caption ldx capn
        lda #255
        sta capn
        lda txl,x
        sta p0
        lda txh,x
        sta p0+1
        ldy #255                        ; string length
-       iny
        lda (p0),y
        bne -
        sty mt
        lda #40
        sec
        sbc mt
        lsr a                           ; first column
        sta mt2                ; first column
        ldx #0
_c      txa
        pha
        sec
        sbc mt2
        cmp mt                          ; outside the text: space
        bcs _b
        tay
        lda (p0),y
        sec                             ; font starts at ASCII 32
        sbc #32
        .byte $2c                       ; $2c = BIT abs: swallows the next "lda #0"
_b      lda #0
        ldy #0
        sty p1+1
        asl a                           ; * 8 bytes per character
        rol p1+1
        asl a
        rol p1+1
        asl a
        rol p1+1
        clc
        adc #<font
        sta p1
        lda p1+1
        adc #>font
        sta p1+1
        pla
        pha
        ldy #0
        sty b1
        asl a                           ; destination: column * 8 on row 23
        asl a
        asl a
        rol b1
        clc
        adc #<(BM+23*320)
        sta b0
        lda b1
        adc #>(BM+23*320)
        sta b1
        ldy #7
-       lda (p1),y
        sta (b0),y
        dey
        bpl -
        pla
        tax
        inx
        cpx #40
        bne _c
        rts

; irq (line 250, 50 Hz): sing, play the second chip, screen events, sprites.
; ---- 50 times a second ----
irq     pha
        txa
        pha
        tya
        pha
        asl $d019                       ; acknowledge raster interrupt
        lda p0                          ; save p0, main may be using it
        pha
        lda p0+1
        pha
        ldx #0                          ; near bird, SID 1
        jsr singer
        ldx #16                         ; far bird, SID 3
        jsr singer
        jsr second                      ; SID 2 + FM
        jsr show                        ; captions, icon, sky
        jsr frames_                     ; sprites
        inc tl                          ; count pictures
        bne +
        inc th
+       pla
        sta p0+1
        pla
        sta p0
        pla
        tay
        pla
        tax
        pla
        rti

; singer(X = 0 or 16). Takes its next event when the time matches, then
; writes one picture to its SID and moves on by "step".
; Event, 8 bytes: time lo/hi, sound, pitch ratio (128 = 1), step (64 = one
; picture per frame), first picture, end picture, volume.
; the events of a singer: time, sound, pitch, step, first, last, loudness
singer  txa
        lsr a
        lsr a
        lsr a
        tay                     ; 0 or 2
        lda pp,y                        ; Y = X / 8: pointer of this singer
        sta p0
        lda pp+1,y
        sta p0+1
        ldy #0
        lda (p0),y
        cmp tl                          ; not yet time
        bne _go
        iny
        lda (p0),y
        cmp th
        bne _go
        iny
        lda (p0),y
        sta tmp
        iny
        lda (p0),y
        sta v_rat,x
        iny
        lda (p0),y
        sta v_st,x
        iny
        lda (p0),y
        sta v_ph,x
        iny
        lda (p0),y
        sta v_end,x
        iny
        lda (p0),y
        sta v_vol,x
        ldy tmp                         ; sound -> address of its pictures
        lda sndl,y
        sta v_bl,x
        lda sndh,y
        sta v_bh,x
        lda #0
        sta v_pl,x
        sta v_old,x
        sta v_old+1,x
        sta v_old+2,x
        lda #1
        sta v_on,x
        txa
        lsr a
        lsr a
        lsr a
        tay
        lda p0
        clc
        adc #8
        sta pp,y                        ; next event
        lda p0+1
        adc #0
        sta pp+1,y
_go     lda #0
        sta v_big,x
        lda v_on,x
        bne +
        rts
; p0 = address of picture v_ph of the sound
+       ldy v_ph,x              ; picture 18 bytes long
        lda t18l,y
        clc
        adc v_bl,x
        sta p0
        lda t18h,y
        adc v_bh,x
        sta p0+1
        lda v_rat,x
        sta rat
; three voices, unrolled
        .for v_n := 0, v_n < 3, v_n += 1
; frequency: 16 bit value * ratio, then to chip $d400 or $d440
        ldy #v_n*5
        lda (p0),y
        sta m0
        iny
        lda (p0),y
        jsr times
        jsr where                       ; Y = 0 or $40
        lda m0
        sta $d400+v_n*7,y
        lda m1
        sta $d401+v_n*7,y
        sty tmp2
        ldy #v_n*5+2
        lda (p0),y                      ; pulse width byte: << 4 = $d402, >> 4 = $d403
        ldy tmp2
        pha
        asl a
        asl a
        asl a
        asl a
        sta $d402+v_n*7,y
        pla
        lsr a
        lsr a
        lsr a
        lsr a
        sta $d403+v_n*7,y
; control and sustain. The SID cannot raise the sustain level of a running
; envelope, so when a voice gets louder the gate is switched off for one
; write and on again. AD stays 0: the envelope follows the sustain value.
        ldy #v_n*5+3
        lda (p0),y
        sta tmp
        iny
        lda (p0),y
        ldy tmp2
        cmp v_old+v_n,x
        beq +
        bcc +
        pha
        lda tmp                 ; louder: begin again
        sta $d404+v_n*7,y               ; gate off (control without bit 0)
        pla
+       sta v_old+v_n,x
        sta $d406+v_n*7,y               ; $d406: sustain / release 0
        cmp v_big,x                     ; remember the loudest voice
        bcc +
        sta v_big,x
+       lda tmp
        ora #1                          ; gate on
        sta $d404+v_n*7,y
        .endfor
; filter registers: cutoff high, resonance/routing, mode; the volume nibble
; comes from the event, not from the picture
        ldy #15
        lda (p0),y
        ldy tmp2
        sta $d416,y
        ldy #16
        lda (p0),y
        ldy tmp2
        sta $d417,y
        ldy #17
        lda (p0),y
        and #$70                        ; filter mode bits only
        ora v_vol,x
        ldy tmp2
        sta $d418,y
; position += step / 64 (as 8.8: step * 4)
        lda #0                  ; on by the step, in 64ths
        sta tmp
        lda v_st,x
        asl a
        rol tmp
        asl a
        rol tmp
        clc
        adc v_pl,x
        sta v_pl,x
        lda v_ph,x
        adc tmp
        sta v_ph,x
        cmp v_end,x                     ; reached the end picture?
        bcs +
        rts
; sound finished: all gates, waveforms and sustains off
+       lda #0                  ; over
        sta v_on,x
        sta v_old,x
        sta v_old+1,x
        sta v_old+2,x
        ldy tmp2
        sta $d404,y
        sta $d40b,y
        sta $d412,y
        sta $d406,y
        sta $d40d,y
        sta $d414,y
        rts
; where: Y = chip offset of this singer
where   cpx #0                  ; first or third chip
        beq +
        ldy #$40
        rts
+       ldy #0
        rts
; times: (A:m0) * ratio / 128 -> m1:m0, saturates at $ffff. 16 x 8 shift and
; add; ratio 128 is skipped.
; A:m0 times rat / 128 to m1:m0
times   ldy rat
        bpl +                           ; below 128: bit 7 clear, multiply
        cpy #128
        bne +
        sta m1
        rts
+       sta m1
        stx tmp2
        lda #0
        sta m2
        ldx #0                  ; sum in X:A:tmp  ; accumulate in s2:s1:tmp (s1, s2 are zero on entry)
        stx tmp
        sty b2
        ldy #8
_l      lsr b2
        bcc _n
        lda tmp
        clc
        adc m0
        sta tmp
        lda s1
        adc m1
        sta s1
        lda s2
        adc m2
        sta s2
_n      asl m0
        rol m1
        rol m2
        dey
        bne _l
        asl tmp                 ; twice, then the upper 16 bits  ; result = product * 2 / 256
        rol s1
        rol s2
        bcs _big
        lda s1
        sta m0
        lda s2
        sta m1
_e      lda #0
        sta s1
        sta s2
        ldx tmp2
        rts
_big    lda #255                        ; overflow: clip
        sta m0
        sta m1
        bne _e
b2      = $50                           ; zero page of the multiply
s1      = $51
s2      = $52

; second: the hand written part. Stream records: frames to wait, count, then
; count pairs. Register < 25 goes to SID 2 ($d420+reg), higher ones to FM.
; the second chip and FM: pictures to wait, number, register and value ..
second  lda wait_
        beq _now
        dec wait_
        rts
_now    ldy #1                          ; count 0 = end of stream
        lda (p3),y
        beq _end
        tax
_l      iny
        lda (p3),y
        cmp #25
        bcs _fm
        sty tmp
        iny
        pha                             ; value of a SID pair
        lda (p3),y
        sta tmp2
        pla
        tay
        lda tmp2
        sta $d420,y
        ldy tmp
        iny
        bne _x
_fm     sta $df40                       ; FM: $df40 = register
        iny
        lda (p3),y
        nop
        nop
        sta $df50                       ; $df50 = value
_x      dex
        bne _l
        iny
        tya                             ; advance over the record
        clc
        adc p3
        sta p3
        bcc +
        inc p3+1
+       ldy #0
        lda (p3),y
        sta wait_
        beq _now
        dec wait_                       ; this frame counts as one
        rts
_end    lda #255
        sta wait_
        rts
; fmw(A = register, Y = value) for the FM chip
fmw     sta $df40
        nop
        nop
        sty $df50
        rts

; show: all screen events due in this frame. 4 bytes: time lo/hi, kind, value.
; kind 0 caption, 1 icon, 2 sky stage, 3 restart.
; what is seen: time, kind (0 text, 1 icon, 2 sky, 3 from the start), which
show    ldy #0
        lda (p2),y
        cmp tl
        bne _r
        iny
        lda (p2),y
        cmp th
        bne _r
        iny
        lda (p2),y
        tax
        iny
        lda (p2),y
        cpx #0
        bne +                           ; ask main to draw it
        sta capn
+       cpx #1
        bne +
        sta icon
+       cpx #2
        bne +
        sta stage
        ldy #0                          ; redraw sky rows from the top
        sty skyr
+       cpx #3
        bne +
        sta again
+       lda p2
        clc
        adc #4
        sta p2
        bcc show
        inc p2+1
        bne show
; S0 = sprite pointer of the first sprite
_r      rts

; the bird: beak as wide as the sound is loud
S0      = (SPR-$4000)/64
; frames_: bird poses. The beak opens when the near bird is loud; the icon
; bobs; the far bird hops.
frames_ inc ani
        ldx #0
        lda v_big                       ; loudest sustain >= level 6
        cmp #$60
        bcc +
        inx
+       stx sing
        txa                             ; pose 2 starts 4 sprites further
        beq +
        ldx #4
+       ldy #3
-       txa                             ; pointers of sprites 1-4
        clc
        adc bparts,y
        sta SCR+$3f9,y
        dey
        bpl -
        lda #S0+8                       ; beak sprite: 8 shut, 9 open
        clc
        adc sing
        sta SCR+$3f8
        lda #BY                         ; head up by one line when singing
        sec
        sbc sing
        sta $d001
        lda icon                        ; bit 7 = no icon: sprite 5 off
        bpl +
        lda $d015
        and #%11011111
        sta $d015
        bne _far
+       clc                             ; icons start at sprite 10
        adc #S0+10
        sta SCR+$3fd
        lda $d015
        ora #%00100000
        sta $d015
        lda ani                 ; it floats a little
        lsr a
        lsr a
        lsr a
        and #7
        tax
        lda bob,x
        clc
        adc #BY-26
        sta $d00b
_far    lda #S0+19                      ; sprite 19: the far bird
        sta SCR+$3fe
        lda v_big+16                    ; its loudness; carry = loud
        cmp #$50
        lda #0
        rol a                           ; y = WYs-12 - carry (computed without sbc on a variable)
        eor #255
        sec
        adc #WYs-12
        sta $d00d
        lda #0                          ; colour of sprite 6: black
        sta $d02d
        rts
bparts  .byte S0,S0+1,S0+2,S0+3
bob     .byte 0,0,1,2,2,2,1,0
code_end
        .include "build/sky.inc"        ; WY, sky colour table
        .include "build/stars.inc"      ; star tables
        .include "build/song.asm"       ; events, texts, FM init, address tables
        .align 256
kinds   .binary "build/scene.bin",8000  ; page aligned: the 1000 cell kinds (file offset 8000)
        .align 8                        ; 8x8 font
font    .binary "font.bin"
        .cerror * > SPR, "too long"
* = SPR
        .binary "build/spr.bin"         ; bird, beak, icon sprites (art.py)
        .cerror * > SCR, "too many pictures"
* = SCR
        .fill 1024,0                    ; screen, filled at run time
* = BM
        .binary "build/scene.bin",0,8000  ; bitmap: first 8000 bytes of scene.bin
* = $8000
        .include "build/song2.asm"      ; SID 2/FM stream and sound pictures (song.py)
last
