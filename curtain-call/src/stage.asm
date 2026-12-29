; ============================================================================
; curtain-call/stage.asm : everything visible, and the raster interrupt that
; drives the whole show. Included by main.asm.
;
; Screen: rows 0-13 the city in extended colour mode (ECM: 64 glyphs, the top
; two bits of the code choose one of 4 background colours), rows below in
; normal mode for the words.
;
; Interrupt chain, one per band (bandl):
;   bands 0-7  change $d021: the sky gradient
;   band 8     street/snow colour, ECM off, sprites become the 4 singers
;   band 9     black text area; sprites of the sky again; sing; game logic
; 8 sprites are therefore used twice per frame.
;
; Phases: 0 the singers walk in while the clock strikes, 1 they sing (two
; verses), 2 they bow; then begin again.
; ============================================================================
; The stage: sky, city, snow, four singers, words. All in the interrupt
BANDS   = 10
bandl   .byte 45, 66, 82, 90, 98, 106, 114, 154, 162, 218  ; raster lines where each band starts
        .align 64
; sky from night to day, seven bands, then the street
; 8 sky sets of 8 bands each (row = stage)
sky     .byte 0,0,0,6,6,6,6,0
        .byte 0,0,6,6,6,6,4,0
        .byte 0,6,6,6,6,4,4,0
        .byte 6,6,6,6,4,4,10,0
        .byte 6,6,6,4,4,10,8,0
        .byte 6,6,4,4,10,8,7,0
        .byte 6,14,14,4,10,10,7,0
        .byte 14,14,14,3,3,7,7,0
snow    .byte 6,6,6,14,14,14,14,15      ; street colour per stage
moonc   .byte 1,1,15,15,14,14,14,14     ; moon colour per stage
clock   .byte 5,5,6,6,7,7,8,8           ; clock sprite number (hour 5..8) per stage
wlit    .byte 9,8,10,7,7,1,8,7          ; colours of a lit window
; screen row addresses
rowl    .byte <(SCR+range(25)*40)
rowh    .byte >(SCR+range(25)*40)
tox     .byte 26,62,98,134              ; places of the singers, half resolution  ; x/2 where each singer stops
fromx   .byte 0,0,172,172               ; x/2 where each one walks in from
bcol    .byte 12,8,10,1                ; own colours  ; body colours
; texts, zero terminated
title   .null "CURTAIN CALL"
sub     .null "last song of the night"
names   .null "MOSS  soprano"
        .null "CLOD  alto"
        .null "THE BAKER  tenor"
        .null "SKULL  bass"
        .null "good morning."

; stinit: VIC bank, pointers, colours, city picture, choir, IRQ vectors.
stinit  lda $dd00
        and #$fc                        ; $dd00 bits 0-1 = 00 (inverted): VIC bank 3, $c000-$ffff
        sta $dd00
        lda #$02
        sta $d018                       ; $d018: screen at $c000, characters at $c800
        lda #8
        sta $d016                       ; $d016: 40 columns, hires
        lda #0
        sta $d020                       ; border black
        sta $d021                       ; $d021 background colour 0
        sta $d022                       ; $d022 background 1 (ECM codes 64-127): front houses, black
        sta $d01b                       ; $d01b: sprites in front
        sta $d025                       ; $d025 sprite multicolour 0: black
        lda #1
        sta $d026                       ; $d026 sprite multicolour 1: white
        lda #11
        sta $d023                       ; $d023 background 2 (ECM codes 128-191): rear houses, dark grey
; city characters (560 bytes) and their colours
        ldx #0
-       lda city,x
        sta SCR,x
        lda city+256,x
        sta SCR+256,x
        lda citycol,x
        sta $d800,x
        lda citycol+256,x
        sta $d900,x
        lda #$a0                        ; $a0 = space: rows 14-24
        sta SCR+$230,x
        sta SCR+$2e8,x
        inx
        bne -
; last 48 bytes of the map (560 = 512 + 48)
        ldx #47
-       lda city+512,x
        sta SCR+512,x
        lda citycol+512,x
        sta $da00,x
        dex
        bpl -
        lda #$ac                        ; seed of the random generator
        sta ir
        lda #$e1
        sta irh
        jsr sinit                       ; choir and FM set up
        jsr begin                       ; reset the show
; interrupt and NMI vectors in RAM
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #0
        sta band
        lda #44                         ; first interrupt one line above band 0
        sta $d012
        lda #$5b                        ; $d011 = $5b: ECM on, screen on, 25 rows, YSCROLL 3
        sta $d011
        lda #$ff
        sta $d015
        lda #1                          ; enable raster interrupt
        sta $d01a
        sta $d019
        rts
; nostar(X): remove star X. star(X): draw star X. starl/starh from map.inc.
nostar  lda starl,x
        sta ps
        lda starh,x
        clc
        adc #>SCR
        sta ps+1
        lda #C_sky
        ldy #0
        sta (ps),y
        rts
star    lda starl,x
        sta ps
        sta pc
        lda starh,x
        clc
        adc #>SCR
        sta ps+1
        adc #$18                        ; $c0xx -> $d8xx: colour RAM address (carry is clear)
        sta pc+1
        txa
        and #3
        tay
        lda _sc,y
        pha
        lda _st,y
        ldy #0
        sta (ps),y
        pla
        sta (pc),y
        rts
_st     .byte C_s1,C_s2,C_s1,C_s3       ; glyph and colour variants by star number & 3
_sc     .byte 12,15,11,1

; begin: put everything back to the first night (also the loop).
; back to the night
begin   lda #0
        sta phase
        sta cntl
        sta cnth
        sta stage
        sta bow
        sta bow+1
        sta bow+2
        sta bow+3
        sta wpos
        sta line
        lda #255
        sta osyl
        lda #0
        sta wmode
        lda #GROUND
        sta suny
        ldx #47
-       jsr star
        dex
        bpl -
        ldx #62                 ; no sun yet
        lda #0
-       sta SPR+(SUN-P0)*64,x
        dex
        bpl -
        ldx #3
-       lda fromx,x
        sta mx,x
        dex
        bpl -
        lda #<events
        sta evp
        lda #>events
        sta evp+1
        lda #1
        sta evd
        lda #255
        sta syl                         ; no syllable yet
        jmp clear
; title and subtitle on rows 22 and 23
titles  lda #<title
        ldx #>title
        ldy #22
        jsr center
        lda #<sub
        ldx #>sub
        ldy #23
        jmp center

nmi     rti                             ; RESTORE does nothing
; irq: one handler for all bands; "band" says which one this is.
irq     pha
        txa
        pha
        tya
        pha
        lda #1                          ; acknowledge raster interrupt
        sta $d019
        ldx band
        cpx #8
        bcs _low
; sky band: colour = sky[stage*8 + band]
        lda stage
        asl a
        asl a
        asl a
        ora band
        tay
        lda sky,y
        sta $d021               ; about 60 cycles after the line began: in the right border
        cpx #0
        bne _nx
        lda #$5b                        ; band 0: ECM on again for the city
        sta $d011
_nx     inx
        stx band
; next interrupt one line before the next band
        lda bandl,x
        sec
        sbc #1
        sta $d012
        bne _x                          ; always taken
; (Z still set from cpx #8: band 8 falls through, band 9 jumps)
_low    bne _txt
        ldy stage               ; the snow, and the singers take the sprites
        lda snow,y
        .fill 6,$ea                     ; 6 NOPs = 12 cycles: moves the colour write out of the visible line
        sta $d021
        lda #$1b
        sta $d011                       ; ECM off: text rows use all 256 characters
        jsr lower                       ; singers' sprites
        ldx #8                          ; then continue at _nx with band = 9
        jmp _nx
; band 9: bottom of the screen. All the work of one frame happens here.
_txt    ldy #0
        .fill 9,$ea                     ; delay so the change falls in the border
        sty $d021
        sty band
        lda #44
        sta $d012
        jsr upper                       ; sky sprites for the next frame
        jsr sing                        ; choir (sing.asm)
        jsr play                        ; show logic
        jsr places                      ; where the singers stand next frame
_x      pla
        tay
        pla
        tax
        pla
        rti

; upper: sprites 0-4 = eyes, cat, clock, moon, sun. Set up during the bottom
; of the frame so they are ready for the top of the next.
; sprites of the sky: eyes, cat, clock, moon, sun
upper   lda #0
        sta $d015
        sta $d01c
        sta $d017
        sta $d01d
        lda #%00010000          ; the sun stays behind the roof  ; $d01b: sprite 4 (sun) behind the characters
        sta $d01b
        ldx #9                          ; x,y of sprites 0-4
-       lda _xy,x
        sta $d000,x
        dex
        bpl -
        lda suny                        ; the sun's y moves
        sta $d009
        lda #%00000011                  ; $d010: sprites 0 and 1 are right of x = 255
        sta $d010
        lda frm                 ; eyes shut now and then  ; frm 0..7 of 256: eyes closed (black)
        cmp #8
        lda #0
        bcc +
        lda #13
+       sta $d027
        lda #0
        sta $d028
        lda #7
        sta $d029
        sta $d02b
        ldy stage                       ; moon colour follows the sky
        lda moonc,y
        sta $d02a
        lda #P0+11                      ; sprite pointers: eyes,
        sta SCR+$3f8
        lda frm                         ; cat, two tail positions, 32 frames each
        and #$20
        beq +
        lda #1
+       clc
        adc #P0+9
        sta SCR+$3f9
        lda clock,y                     ; clock showing the hour,
        clc
        adc #P0
        sta SCR+$3fa
        lda #P0                         ; moon,
        sta SCR+$3fb
        lda #SUN                        ; sun
        sta SCR+$3fc
        lda #%00011111
        cpy #7                  ; the moon leaves when the day is there  ; stage 7 = day: no moon sprite
        bne +
        lda #%00010111
+       sta $d015
        rts
_xy     .byte 0,86, 0,86, 168,106, 204,52, SUNX,0

; lower: sprites 0-3 = mouths, 4-7 = bodies, all expanded in X and Y. Lower
; numbers have priority, so the mouth is in front of the body. All values were
; prepared by places; the code is unrolled because there are few raster lines.
; the singers: mouths 0 to 3 in front of bodies 4 to 7. Worked out before, there are only a few lines to set them
lower   lda #0
        sta $d015
        sta $d01b
        .for i in range(17)             ; $d000-$d010: positions and x MSBs
        lda lsh+i
        sta $d000+i
        .endfor
; pointers: mouth shape, body
        .for i in range(4)
        lda lmo+i
        sta SCR+$3f8+i
        lda #P1+i
        sta SCR+$3fc+i
        .endfor
        lda #$ff                        ; expand Y, expand X, enable
        sta $d017
        sta $d01d
        sta $d015
        lda #$f0                        ; sprites 4-7 multicolour
        sta $d01c
        ldx #3
-       lda bcol,x
        sta $d02b,x
        lda #0
        sta $d027,x
        dex
        bpl -
        rts
lsh     .fill 17                        ; prepared $d000-$d010
lmo     .fill 4                         ; prepared mouth pointers
; places: fill lsh/lmo from the singers' x (mx, half resolution), sway, hop,
; bow and mouth shape.
places  lda #0
        sta it2
        ldx #3
_l      txa
        asl a
        tay
        lda mx,x
        asl a                           ; x * 2, carry = ninth bit
        sta lsh,y                       ; same x for mouth and body sprite
        sta lsh+8,y
        lda it2                 ; ninth bit
        bcc +
        ora _b,x                        ; $11 << n: bit n (mouth) and n+4 (body)
+       sta it2
; sway: pairs move one pixel, every 32 frames
        txa                     ; they sway, two and two
        and #1
        asl a
        asl a
        asl a
        asl a
        asl a
        eor frm
        and #$20
        beq +
        lda #1
+       clc
        adc #171                        ; base y
        sec
        sbc hop
        clc
        adc bow,x
        sta lsh+1,y
        sta lsh+9,y
        lda _m,x
        clc
        adc mm,x
        sta lmo,x
        dex
        bpl _l
        lda it2
        sta lsh+16
        rts
_b      .byte $11,$22,$44,$88           ; x MSB bits per singer
_m      .byte P1+4,P1+9,P1+14,P1+19     ; first mouth sprite of each singer (5 shapes each)

; play: once per frame. Mouths, windows, bell, then the current phase.
play    inc frm
; mm = a 4 step delay line of the mouth shape, one frame apart per singer
        lda mm+2                ; nobody opens the mouth at the same moment
        sta mm+3
        lda mm
        sta mm+2
        lda mm+1
        sta mm
        lda mouth
        sta mm+1
        jsr win                         ; two windows per frame
        lda bellt                       ; bell running?
        beq +
        dec bellt
        bne +
        lda #$b8                ; let the bell ring out
        ldy #0
        jsr fmw                         ; key off on FM channel 8
+       lda phase
        beq _come
        cmp #1
        beq _song
        jmp bows
; phase 0: the clock strikes every 64 frames, the singers walk in one after
; another. At frame 346 (cnt = $015a) the song starts.
; the clock strikes, they walk to their places
_come   lda #0
        sta mouth
        inc cntl
        bne +
        inc cnth
+       lda cntl
        cmp #4                          ; frame 4: title
        bne +
        lda cnth
        bne +
        jsr titles
+       lda cntl
        and #63                         ; every 64 frames ...
        cmp #1
        bne +
        lda cnth
        bne _walk                       ; ... during the first 256: one stroke
        jsr bell
        jmp _walk
+
_walk   lda #0
        sta hop
        ldx #3
_w      txa                     ; one after the other  ; singer x starts at frame x*64
        asl a
        asl a
        asl a
        asl a
        asl a
        asl a
        ldy cnth
        bne +
        cmp cntl
        bcs _n
+       lda mx,x
        cmp tox,x
        beq _n                          ; there
        bcc +
        dec mx,x                        ; too far right: dec dec inc = one left; too far left: inc only
        dec mx,x
+       inc mx,x
        lda frm                         ; walking step: 2 pixels up, 4 frames
        and #4
        lsr a
        ora hop
        sta hop
_n      dex
        bpl _w
        lda cnth
        cmp #1
        bne _r
        lda cntl                        ; frame $015a
        cmp #90
        bne _r
        lda #1
        sta phase
        sta singing                     ; the choir starts (sing.asm)
        jsr clear
_r      rts
; phase 1: follow the choir. When the syllable changes: unlight the old word,
; new text line if needed, light the new one; in verse 2 remove stars and
; raise the sun.
_song   lda singing
        bne +                           ; still singing
        lda #2
        sta phase
        lda #0
        sta cntl
        sta cnth
        sta mouth
        rts
+       lda syl
        cmp osyl                        ; no new syllable
        beq _r
        ldx osyl                ; the sung syllable is lit
        sta osyl
        cpx #255
        beq +
        lda #15
        jsr paint                       ; light grey again
+       ldx osyl
        lda sline,x
        cmp line                        ; new line of text?
        bne +
        cpx #0                          ; (syllable 0 shares line number 0 with the start value)
        bne _same
+       jsr newline
_same   ldx osyl
        lda #7                          ; yellow
        jsr paint
        ldx line                ; day comes with the second verse
        cpx #7                          ; lines 7-13 = second verse
        bcc _r
        lda osyl                ; a star less for each syllable
        sec                             ; syllables 45.. take away stars 0..
        sbc #45
        tax
        jsr nostar                      ; sun already up
        lda suny
        cmp #80
        bcc _r
; sprite SUN starts empty; per step one more row is copied from SUN+1
        dec suny
        lda #GROUND             ; one more row of the sun
        sec
        sbc suny
        cmp #22                         ; only 21 rows
        bcs _r
        tax
        lda _t3-1,x
        tay
        ldx #2
-       lda SPR+(SUN+1-P0)*64,y
        sta SPR+(SUN-P0)*64,y
        iny
        dex
        bpl -
        rts
_t3     .byte range(21)*3               ; byte offset of each sprite row

; paint(X = syllable, A = colour): colour RAM of row 22.
paint   pha
        lda slen,x
        sta it1
        ldy scol,x
        pla
-       sta $d800+22*40,y
        iny
        dec it1
        bne -
        rts
; newline(A = line): set stage and window mode, show the text on row 22.
newline sta line
        tay
        lsr a                           ; stage = line / 2
        sta stage
        lda _wm,y
        sta wmode
        lda #0
        sta wpos
        jsr clear
        ldy line
        lda ltl,y
        ldx lth,y
        ldy #22
        jmp center
; what the windows do in each line of the song
_wm     .byte 0,0,1,1,2,3,4, 0,0,3,1,1,1,2  ; window mode of each of the 14 lines

; clear: rows 21-23 to spaces, colour light grey
clear   ldx #119
-       lda #$a0
        sta SCR+21*40,x
        lda #15
        sta $d800+21*40,x
        dex
        bpl -
        rts
; text at A, X in the middle of row Y
; center(A/X = string, Y = row): centred, characters | $80 (font sits at 160-255)
center  sta pt
        stx pt+1
        lda rowl,y
        sta ps
        lda rowh,y
        sta ps+1
        ldy #255
-       iny
        lda (pt),y
        bne -
        tya                             ; length / 2
        lsr a
        eor #$ff                        ; A = 20 - length/2
        sec
        adc #20
        clc
        adc ps
        sta ps
        bcc +
        inc ps+1
+       ldy #0
-       lda (pt),y
        beq +
        ora #$80
        sta (ps),y
        iny
        bne -
+       rts

; win: change two windows per frame (win calls _one, then falls into it).
; two windows a picture. Modes: 0 few lamps, 1 they dance, 2 dark, 3 one after the other, 4 all out but one
win     jsr _one
_one    ldy wmode
        cpy #3
        bcs _row                        ; modes 3 and 4 go through the windows in order
_rnd    jsr irnd
        cmp #192                        ; 192 windows
        bcs _r
        tax
        jsr irnd
        ldy wmode
        cpy #2                          ; mode 2: switch off
        beq _off
        cmp _p,y                        ; mode 0: 70/256 lit, mode 1: 150/256 lit
        bcs _off
        and #7
        tay
        lda wlit,y
        jmp set
_off    lda #0
        jmp set
_r      rts
_p      .byte 70,150                    ; limits for modes 0 and 1
; ordered: one window per call, wpos counts 0..192
_row    ldx wpos
        cpx #192
        beq _r
        inc wpos
        cpy #4
        beq _last
        lda frm                 ; slowly: one a picture  ; these three loads have no effect (A is overwritten)
        lsr a
        lda wmode
        lda #7
        jmp set
_last   cpx #101                        ; mode 4: all dark except number 101
        bne _off
        lda #1
; set(X = window, A = colour, 0 = dark): write its colour RAM cell.
set     sta it1                 ; window X gets colour A, 0 is dark
        lda winl,x
        sta pw
        lda winh,x
        clc                             ; + $d8: colour RAM page
        adc #$d8
        sta pw+1
        lda winl,x              ; front houses show a dark window in grey, back ones in black
        sta ps
        lda winh,x
        clc
        adc #>SCR
        sta ps+1
        ldy #0
        lda (ps),y                      ; screen code bit 7: rear house (grey background)
        bmi _bk
        lda it1
        bne +
        lda #11                         ; front house is black: a dark window shows in dark grey
        bne +
_bk     lda it1
+       sta (pw),y
        rts
; irnd: 16 bit xorshift generator, returns a byte in A.
irnd    lda irh
        lsr a
        lda ir
        ror a
        eor irh
        sta irh
        ror a
        eor ir
        sta ir
        eor irh
        sta irh
        rts

; bell: one FM stroke on channel 8, key off after 40 frames.
bell    lda #40
        sta bellt
        lda #$b8
        ldy #0                          ; register $b8: key off first
        jsr fmw
        lda #$a8                        ; $a8: f-number low
        ldy #<$2b2              ; g below middle c
        jsr fmw
        lda #$b8                        ; $b8: key on, block 2, f-number high
        ldy #$20 | 2<<2 | >$2b2
        jmp fmw

; phase 2: names one by one, each singer bows, "good morning.", restart.
; one by one they step forward, then it is day
bows    lda frm                 ; three pictures of four: they take their time  ; advance on 3 of every 4 frames
        and #3
        bne +
        rts
+       inc cntl
        bne +
        inc cnth
+       lda #7                          ; full day
        sta stage
        lda cntl
        and #63
        cmp #20
        bne _bw                         ; at step 20 of every 64 ...
        lda cnth                        ; ... for the first 256 steps: a name
        cmp #1
        bcs _end
        lda cntl                        ; cnt / 64 = which singer
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        sta it2
        jsr _name
        jsr bell
; bow: 32 steps starting at x*64 + 20, offset 0..7..0 pixels down
_bw     ldx #3                  ; a bow: down and up
_b      lda cnth
        bne _z
        txa
        asl a
        asl a
        asl a
        asl a
        asl a
        asl a
        adc #20                         ; (carry is clear after the shifts)
        sta it1
        lda cntl
        sec
        sbc it1
        cmp #32
        bcs _z
        cmp #16
        bcc +
        eor #31                         ; mirror the second half
+       lsr a
        jmp _s
_z      lda #0
_s      sta bow,x
        dex
        bpl _b
        lda cnth                        ; after 1024 steps start over
        cmp #4
        bne _r
        jmp begin
_end    bne _r                          ; step $0114: the last word
        lda cntl
        cmp #20
        bne _r
        lda #4
        sta it2
        lda #2                          ; windows off
        sta wmode
        jsr _name
        jmp bell
_r      rts
; _name: print string number it2 from the "names" list on row 22
_name   jsr clear
        ldy it2
        lda #<names
        sta pt
        lda #>names
        sta pt+1
_f      cpy #0
        beq _g                          ; skip it2 zero terminated strings
        sty it1
        ldy #255
-       iny
        lda (pt),y
        bne -
        tya
        sec
        adc pt
        sta pt
        bcc +
        inc pt+1
+       ldy it1
        dey
        jmp _f
_g      lda pt
        ldx pt+1
        ldy #22
        jmp center
