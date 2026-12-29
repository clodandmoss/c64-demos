; ============================================================================
; no-two-alike/irq.asm : the raster interrupt and everything that must run in
; time. Included by main.asm at $4000.
;
; Three interrupts per PAL frame:
;   line 251  ("main" irq): sprites for the top, music, one row job, keys,
;             falling snow, caption text, tick counter
;   line  90  sprites for the middle band
;   line 180  sprites for the bottom band
; 8 hardware sprites show 16 flakes: each sprite has a second life 128 lines
; below the first (y eor $80).
;
; Jobs hung on the player's row clock (frame = 0..10 inside one sixteenth):
;   frame 0 rowlive (where are we in the song), frame 5 fmlive (bells),
;   frame 9 hard (hard restart of the singing voice).
; ============================================================================
; Interrupt: carol, falling snow (8 sprites, used twice), live bells, words in the snow, keys
; Entry from $fffe. Which of the three lines fired is read from $d012.
irq     sta ia
        stx ix
        sty iy
        lda #1                          ; $d019: acknowledge the raster interrupt
        sta $d019
        lda $d012
        cmp #200
        bcs _main
        cmp #150
        bcs _low
        lda #180                        ; next: line 180
        sta $d012
        lda #90-21                      ; multiplex for line 69 onwards (line minus sprite height 21)
        jmp _mux
; --- line 180: next is the main irq at 251
_low    lda #251
        sta $d012
        lda #180-21
_mux    jsr mux
        jmp _out
; --- line 251: next is line 90
_main   lda #90
        sta $d012
        lda #251-21                     ; the mux argument for the top of the next frame
        jsr mux
        jsr p_play                      ; writes last frame's SID shadow first, then computes (player.asm)
        lda frame
        bne +
        jsr rowlive
        jmp _k
+       cmp #5
        bne +
        jsr fmlive
        jmp _k
+       cmp #SPEED-2
        bne _k
        jsr hard                        ; SPEED-2: two frames before the next row
; Once per frame: keyboard, flake movement, caption drawing, clocks.
_k      jsr keys
        jsr move
        jsr words
        inc frc                         ; frame counter
        dec scl3                        ; every third frame: one tick (main's idle() waits for it)
        bpl _out
        lda #2
        sta scl3
        inc sclk
_out    lda ia
        ldx ix
        ldy iy
        rti

; mux(A = line): hardware sprite x shows flake x if that flake is still below
; line A (difference positive), else its partner x+8 (y eor $80).
; Set each sprite to the flake that comes next below line A
mux     sta mt
        ldx #0
_l      lda fyh,x
        sec
        sbc mt
        bmi +                           ; N flag of (y - line) decides
        txa
        tay
        lda fyh,x
        jmp _s
+       txa
        ora #8
        tay
        lda fyh,x
        eor #$80                        ; second instance: 128 lines further
_s      sta sy
        lda fptr,y                      ; sprite pointer
        sta $07f8,x
        lda fcol,y                      ; sprite colour
        sta $d027,x
        lda fxh,y
        lsr a                           ; bit 8 of x goes to carry ...
        ror msb                         ; ... and is shifted into msb; after 8 sprites bit x = sprite x
        lda fxl,y
        pha
        txa
        asl a
        tay
        lda sy
        sta $d001,y                     ; $d001 + 2x: sprite y
        pla
        sta $d000,y                     ; $d000 + 2x: sprite x low
        inx
        cpx #8
        bcc _l
        lda msb                         ; $d010: the 8 ninth x bits
        sta $d010
        rts

; move: 8 heights (8.8 fixed point) and 16 swaying x positions
; (x = base + sway[phase]). One flake per frame is checked: while it is above
; the visible screen it gets a new random x, once.
move    ldx #7
-       lda fyl,x
        clc
        adc spd,x
        sta fyl,x
        bcc +
        inc fyh,x
+       dex
        bpl -
        ldx #15
_x      lda phl,x
        clc
        adc phs,x
        sta phl,x
        bcc +
        inc phh,x
+       ldy phh,x
        lda sway,y
        clc
        adc xbl,x
        sta fxl,x
        lda xbh,x
        adc #0
        sta fxh,x
        dex
        bpl _x
        lda frc                 ; a flake that is out of sight starts somewhere else  ; one of the 16, in turn
        and #15
        tax
        and #7
        tay
        lda fyh,y
        cpx #8
        bcc +
        eor #$80                        ; partner sprite: the other half of the y range
+       cmp #4                          ; y 4..23 = out of sight above the screen
        bcc _r
        cmp #24
        bcs _far
        lda fmov,x
        bne _r
        inc fmov,x                      ; flag: already moved during this pass
        jsr rnd
        sta xbl,x
        jsr rnd
        and #1
        sta xbh,x
        beq +
; x bit 8 set: keep the low byte 0..63 so x stays on screen
        lda xbl,x               ; 256 to 319
        and #63
        sta xbl,x
        rts
; else make sure x is not left of 20
+       lda xbl,x
        cmp #20
        bcs _r
        adc #40
        sta xbl,x
_r      rts
_far    lda #0
        sta fmov,x
        rts

; rowlive (frame 0 of each row). Derives from bar/row of the player:
;  cp     offset of the current half bar's chord in chot
;  phase  0 = 4 bars of night, 1 = 12 bars growing, 2 = 4 bars singing
;  vrow   row inside that part
; then: air changes (phase 1), the sung note (phase 2), captions, windows.
; Row clock: where in the verse, which chord, which air
rowlive lda row
        cmp #6
        lda bar                         ; carry = second half of the bar
        rol a                   ; half bar  ; A = bar*2 + half
        tax
        ldy choix,x                     ; choix (music data): chord number of this half bar
        lda #0
; cp = chord * 12 by repeated addition
        clc
-       dey
        bmi +
        adc #12
        bcc -
+       sta cp
        lda bar                         ; bars 0..3: the night
        cmp #4
        bcs +
        lda #0
        sta phase
        beq _cap
+       sec
        sbc #4                          ; after that, verses of 16 bars
        and #15
        cmp #12
        bcs _sing
        jsr _times
        lda #1
        sta phase
        ldx vrow
        lda keyh                        ; a key was pressed: it keeps deciding the air for 9 rows
        beq +
        dec keyh
        bpl _cap
+       lda airrow,x                    ; airrow[vrow]: bit 7 = a new tune note starts, bits 0-3 = degree
        bpl _cap
        and #15
        clc                             ; rotate by this flake's offset
        adc off
        and #7
        sta airi
        jsr rnd                         ; one time in four: a random air instead
        and #3
        bne +
        jsr rnd
        and #7
        sta airi
+       inc aircnt                      ; tells main to load the new air
        jmp _cap
; --- singing
_sing   sbc #12
        jsr _times
        lda #2
        sta phase
        lda sing
        beq _cap                        ; main has not built song[] yet
        ldx vrow
        lda song,x
        beq _cap
        jsr tone                        ; 1..12 -> note of the chord
        sta tmp
        ldx #2                  ; SID 1 voice 3 is the ice  ; track 2 = SID 1 voice 3, kept free for this
        lda #0
        sta inst,x                      ; instrument 0 of the SID list: 'ice'
        sta leg
        jsr sidnote                     ; start the note (player.asm)
; --- once per bar: captions and windows
_cap    lda row
        bne _x
        ldx bar
        lda pass
        bne +
        lda cap0,x                      ; caption tables for the first time through ...
        jmp _c
+       lda cap1,x                      ; ... and for all later ones
_c      beq +
        sta pend                        ; main loop's words() picks it up
+       lda pass
        bne +
        lda winoff,x                    ; window that goes out at this bar, $ff = none
        bmi +
        tax
        lda winl,x
        sta tpi
        lda winh,x
        sta tpi+1
        ldy #0
        lda #$b0
        sta (tpi),y                     ; colour $b0 = dark grey: the yellow light is off
+       lda bar
        cmp #NBARS-1
        bne _x
        lda #1                          ; the song loops from now on (second pass)
        sta pass
; From bar 71 on (and forever after) one window flickers bluish: a screen.
_x      lda bar                 ; the last window: somebody left a computer on
        cmp #71
        bcs +
        lda pass
        beq _y
+       jsr rnd
        and #3
        tax
        lda _blue,x
        sta $0400+20*40+36
_y      rts
_blue   .byte $30,$e0,$30,$10           ; cyan, light blue, cyan, white
_times  asl a                   ; times 12 plus row  ; A*12 + row = row number inside the part
        asl a
        sta tmp
        asl a
        adc tmp
        adc row
        sta vrow
        rts
; tone(A = 1..12): note number from the current chord's 12 tones
tone    clc                     ; A = 1 to 12: tone of the chord
        adc cp
        tax
        lda chot-1,x
        rts

; fmlive (frame 5): bells on the FM chip.
;  growing: a bell for new tips (track 16) and for wider branches (track 17)
;  singing: an echo of the song, 3 rows later and quieter (track 16)
; Bells: the tips while it grows, an echo of the song after that
fmlive  lda phase
        cmp #2
        beq _sing
        lda newtip
        beq _side
        lsr a
        lsr a
        clc
        adc #1
        cmp #13
        bcc +
        lda #12
+       jsr tone
        ldx #0
        stx newtip                      ; track 16 = FM channel 7
        ldx #16
        ldy #9
        jsr bell
_side   lda newside
        beq _no
        lsr a
        clc
        adc #1
        cmp #13
        bcc +
        lda #12
+       jsr tone
        ldx #0
        stx newside
        ldx #17
        ldy #14
        jmp bell
_sing   lda sing
        beq _no
        lda vrow                        ; echo = the note of 3 rows ago
        cmp #3
        bcc _no
        tax
        lda song-3,x
        beq _no
        jsr tone
        ldx #16
        ldy #4
        jmp bell
_no     rts
; bell(A = note, X = track, Y = attenuation): instrument 0 of the FM list
bell    sta tmp                 ; A = note, X = track, Y = quieter by
        tya                             ; vel is added to the carrier level (bigger = quieter)
        sta vel,x
        lda #0
        sta leg
        sta inst,x
        jmp fmnote

; hard: in phase 2, if the next row has a note, release the singing voice now
; and zero its ADSR, so the SID's ADSR bug does not swallow the next attack.
; Let go early, the next note starts clean
hard    lda phase
        cmp #2
        bne _x
        ldx vrow
        cpx #47                         ; 48 rows in the ring song
        bcs _x
        lda song+1,x
        beq _x
        lda #$fe                        ; gate bit off for track 2
        sta gmask+2
        lda #0
        sta sh+19                       ; shadow of $d413 (AD of SID 1 voice 3)
        sta sh+20                       ; shadow of $d414 (SR)
_x      rts

; keys: scans one of the keys 1..8 per frame (matrix bits below), so each key
; is read every 8 frames. A new press rings a bell and sets the air.
; Keys 1 to 8: a bell for the player, and the note is weather
keys    lda frc
        and #7
        tax
        lda kline,x
        sta $dc00                       ; $dc00: select the keyboard row (active low)
        lda kbit,x
        and $dc01                       ; $dc01: column bit, 0 = pressed
        beq _dn
        lda kbit2,x             ; up
        eor #$ff
        and keyo
        sta keyo
        rts
_dn     lda kbit2,x
        and keyo
        bne _x
        lda kbit2,x
        ora keyo
        sta keyo
        txa
        clc                             ; note the press (edge detection)
        adc off
        and #7
        sta airi
        inc aircnt
        lda #9
        sta keyh
        lda kscale,x                    ; C major from middle C
        ldx bar
        cpx #52                         ; from bar 52 the carol is a whole tone higher
        bcc +
        adc #1                          ; carry is set here, so this adds 2
+       sta tmp
        ldx #17                         ; track 17
        lda #0
        sta vel,x
        sta leg
        lda #1
        sta inst,x                      ; instrument 1 of the FM list: 'cel'
        jmp fmnote
_x      rts
kline   .byte $7f,$7f,$fd,$fd,$fb,$fb,$f7,$f7  ; 1,2 are on PA7; 3,4 on PA1; 5,6 on PA2; 7,8 on PA3
kbit    .byte 1,8,1,8,1,8,1,8           ; column: PB0 or PB3
kbit2   .byte 1,2,4,8,16,32,64,128
kscale  .byte 60,62,64,65,67,69,71,72

; words: captions in row 23, written into the hires bitmap inverted, faded
; in and out through the colour byte. A new caption is drawn 5 characters per
; frame; all 40 columns are redrawn (the texts are padded with spaces).
; Words, pressed into the snow
words   lda capw
        bne _write
        lda frc                         ; fade steps every 4th frame
        and #3
        bne _x
        lda pend
        beq _in                         ; nothing new: fade in (up to 4)
        lda capi
        beq _new                        ; something new: fade out first
        dec capi
        jmp _show
_new    ldx pend
        lda #0
        sta pend
        dex
        lda ctl,x                       ; address of caption text (tabs.py)
        sta capp
        lda cth,x
        sta capp+1
        lda #40
        sta capw
_x      rts
_in     lda capi
        cmp #4
        bcs _x
        inc capi
_show   ldx capi
        lda _ink,x
        ldx #39
-       sta $0400+23*40,x
        dex
        bpl -
        rts
; white on white (invisible) -> light grey, grey, dark grey, blue on white
_ink    .byte $11,$1f,$1c,$1b,$16
_write  ldx #5                  ; five characters a frame
_w      stx tmp+1
        dec capw                        ; capw counts down and is the column
        ldy capw
        lda (capp),y
        sec
        sbc #32                         ; font starts at ASCII 32
        sta tpi
        lda #0
        sta tpi+1
; * 8 bytes per character
        asl tpi
        rol tpi+1
        asl tpi
        rol tpi+1
        asl tpi
        rol tpi+1
        lda tpi
        clc
        adc #<font
        sta tpi
        lda tpi+1
        adc #>font
        sta tpi+1
        lda #0
        sta tpj+1
        lda capw
        asl a
        asl a
        asl a
        rol tpj+1
        clc
        adc #<$2000+23*320              ; row 23 of the bitmap at $2000
        sta tpj
        lda tpj+1
        adc #>$2000+23*320
        sta tpj+1
        ldy #7
-       lda (tpi),y
        eor #$ff                        ; inverted glyph
        sta (tpj),y
        dey
        bpl -
        ldx tmp+1
        dex
        bne _w
        rts
; zero page pointers of the text writer
tpi     = $92
tpj     = $94

; Flake state. fy/spd: 8 sprites (8.8 fixed point, spd = lines per frame /256)
; xb = base x (9 bit), ph/phs = sway phase and speed, fx = resulting x,
; fptr/fcol = sprite pointer and colour, fage = flakes until it may be
; replaced, fmov = already moved while off screen.
fyl     .fill 8
fyh     .fill 8
spd     .fill 8
xbl     .fill 16
xbh     .fill 16
phl     .fill 16
phh     .fill 16
phs     .fill 16
fxl     .fill 16
fxh     .fill 16
fptr    .fill 16
fcol    .fill 16
fage    .fill 16
fmov    .fill 16
