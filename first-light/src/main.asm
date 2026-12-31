; main.asm - "First Light": the picture. A sun that rises very slowly over a sea,
; drawn with no characters and no bitmap at all: one background colour per
; raster line and eight sprites. The sound is in sound.asm.
;
; Built by mk.sh into build/first-light.prg. Needs build/size.inc, look.inc and
; sun.bin (from gen.py) and build/wait.inc (timing nops).
;
; How the picture works:
; - The display enable bit is off while the VIC passes line 48, so no "badline"
;   happens: the VIC reads no screen and no characters and steals no cycles.
;   It is switched on again before line 51, so the border opens. The VIC then
;   shows its idle byte ($3fff = 0), which is all background colour $d021.
; - A loop of exactly 63 cycles (one PAL line) writes $d021 (sky or sea) and
;   $d025 (sun colour) on every one of 200 lines.
; - The sun is 8 multicolour sprites (4 wide, 2 high, Y-expanded) that only use
;   the shared colour $d025. Changing $d025 per line paints the sun; painting a
;   line in the sky colour makes a gap.
; - Sprites steal 11 cycles of a line with 4 sprites, so those lines use a
;   shorter path through the same loop (table "st").
; - The colour tables are recomputed in the border, a quarter per frame.
;
; Memory: $0801 start, $1000 sound and ladder tables, $3c00 sprites,
; $3fff idle byte, $4000 line tables and code. All VIC data is in bank 0.

; FIRST LIGHT. A sun that rises for two minutes without getting anywhere, and then does. Three SIDs and FM.
        .include "vars.inc"
        .include "build/size.inc"
; Zero page of the picture ($e0-$e6). The sound uses $a0 upward (vars.inc).
top = $e0                       ; zero page of the picture
i = $e1                                 ; loop end of the sky update
ph = $e2                                ; set at night start, not read later
open = $e3                      ; how far the gaps in the sun are open: 0 none, 16 usual, 40 no sun
lift = $e4                              ; frames until the next one line step of the sun
bright = $e5                            ; sky brightness: offset into the colour ramp
dim = $e6                       ; 128 is night
; BASIC stub "2026 SYS 2061", then a jump over the data.
* = $0801
        .word $080b, 2026
        .byte $9e
        .text "2061"
        .byte 0,0,0
        jmp start
; The sound code and its tables start at $1000.
        .align $1000
        .include "sound.asm"
        .cerror * > $3c00, "tables too long"
; Sprite shapes, pointers $f0-$f7 ($3c00 / 64).
* = $3c00
        .binary "build/sun.bin"
* = $3fff
        .byte 0                 ; what the picture chip shows when it reads nothing
; One byte per visible line (0 = raster line 50).
* = $4000
sky     .fill 256,0             ; one colour a line  ; $d021 value per line
sun     .fill 256,0                     ; $d025 value per line
st      .fill 256,0             ; 6: four sprites take eleven cycles behind this line, 0: nobody does
        .include "build/look.inc"       ; colour ramps, waves, gradients (gen.py)
; Start: interrupts off for good (this program polls the raster), CIAs silent,
; ROMs out, VIC set up, SIDs volume 0, sprites prepared.
start   sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda #$35
        sta 1
        lda $dc0d
        lda $dd0d
        lda #$0b
        sta $d011                       ; $d011: display off
        lda #$08
        sta $d016                       ; $d016: 40 columns
        lda #0
        sta $d020
        sta $d01b                       ; $d01b: sprites in front
        sta $d01d                       ; $d01d: no X expand
        sta $d015                       ; $d015: sprites off
        sta $d418                       ; SID 1, 2, 3 volume 0
        sta $d438
        sta $d458
        lda #$ff
        sta $d017                       ; $d017: all sprites Y-expanded
        sta $d01c                       ; $d01c: all sprites multicolour
; Sprite pointers $f0-$f7 at $07f8 and X positions: two rows of four, 24 pixels
; apart, centred.
        ldx #7
-       txa
        ora #$f0
        sta $07f8,x
        txa
        and #3
        tay
        lda xpos,y
        pha
        txa
        asl a
        tay
        pla
        sta $d000,y
        dex
        bpl -
        lda #0
        sta $d010                       ; $d010: all X below 256
; A new night: clear the line tables, put the sun low (only 5 lines above the
; horizon), everything dark, restart the sound.
night   ldx #0                  ; ---- a new night ----
        lda #0
-       sta sky,x
        sta sun,x
        inx
        bne -
        lda #0
-       sta st,x
        inx
        bne -
; st[line] = 6 where the sprites are: the short path of the line loop.
        lda #50+H-5
        sta top
        ldx #H-5
        lda #6
-       sta st,x
        inx
        cpx #200
        bne -
        lda #40
        sta open
        lda #128
        sta dim
        lda #BRIGHT0                    ; 0, or a test value from mk.sh
        sta bright
        sta ph
        lda #1
        sta lift
        jsr s_init
; One frame. Wait for raster line 251, then do all the work in the border.
frame   lda #251                ; ---- the lower border ----
-       cmp $d012
        bne -
        lda #$0b                ; no text lines at all: the chip must see this in line 48  ; $d011 with bit 4 = 0 and 25 rows: decides there will be no badlines
        sta $d011
        lda #0
        sta $d015
        jsr s_play                      ; one frame of sound
        lda over                        ; sound says the piece has ended: start over
        bne night
        jsr move
; heaven every 2nd frame, water and disc every 4th, chosen by t bits 0 and 1.
        lda t                   ; a quarter of the picture each time
        lsr a
        bcs +
        jsr heaven
        jmp ++
+       lsr a
        bcs _d
        jsr water
        jmp +
_d      jsr disc
+
; Stable raster without interrupts. Wait for line 44, then three times: wait
; almost one line, read $d012 exactly at the edge of the next line, and spend
; extra cycles if it has not changed yet. After the third step the CPU is at a
; fixed cycle of the line. Then wait past line 48 and switch the display on.
; ---- find the beam to the cycle ----
-       bit $d011               ; lines 256 to 311 have the same low numbers
        bmi -
        ldx #44
-       cpx $d012
        bne -
        ldy #9                  ; 46
-       dey
        bne -
        nop
        nop
        inx
        nop
        cpx $d012
        beq +
        nop
        bit 0
+       ldy #8
-       dey
        bne -
        nop
        nop
        inx
        nop
        cpx $d012
        beq +
        bit 0
+       ldy #8
-       dey
        bne -
        bit 0
        nop
        nop
        inx
        nop
        cpx $d012
        bne +
+       ldy #37                 ; past line 48, and the screen may open  ; delay until after line 48
-       dey
        bne -
        lda #$1b
        sta $d011                       ; $d011 = $1b: display on. Too late for badlines, in time to open
        .include "build/wait.inc"       ; fine tuning nops, so that the colour writes fall in the right cycle
        ldx #0
        jmp lines
        .align 256                      ; keeps the loop branch inside one page (no extra cycle)
; The line loop: exactly 63 cycles per pass.
;   4 x load/store pairs of colour and table = 24 cycles
;   st[x] -> the operand of the branch at _b (self-modifying code)
;   _b "bpl": A is 0 or 6, so it is always taken (3 cycles). It jumps over 0 or
;   6 bytes. The 6 bytes are four nops and "bit 0" = 11 cycles, exactly what 4
;   sprites steal on a line.
lines   lda sky,x               ; ---- 200 lines of 63 cycles, or 52 and four sprites ----
        sta $d021                       ; line's sky or sea colour
        lda sun,x
        sta $d025                       ; line's sun colour (sprite multicolour 0)
        lda st,x
        sta _b+1
_b      bpl *+2                         ; offset patched by the line above
        nop
        nop
        nop
        nop
        bit 0
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        inx
        cpx #200
        bne lines                       ; 200 lines
        lda #0
        sta $d021
        jmp frame                       ; black below the picture, next frame
; move: place the sprites and run the story. Three phases by the time t:
; climb (t < RISE = 6144): slowly lighter, gaps close to "usual", the sun goes up
; one line every 166 frames. Then for FADE frames: it really rises. Then the
; night comes back.
; ---- the sun and the light ----
; Sprites 0-3 at Y = top, 4-7 at top + 42 (carry is set after cpx, so adc #41
; adds 42).
move    ldx #7
-       lda top
        cpx #4
        bcc +
        adc #41
+       pha
        txa
        asl a
        tay
        pla
        sta $d001,y
        dex
        bpl -
        lda #$ff
        sta $d015                       ; all sprites on
        lda t+1
        cmp #>RISE                      ; high byte of RISE
        bcs _up
        lda t
        and #3
        bne +
        lda dim
        beq +
        dec dim
+       lda t
        and #31
        bne +
        lda open
        cmp #17
        bcc +
        dec open
+       lda t                   ; two minutes: 37 lines
        and #63
        bne +
        inc bright
+       dec lift
        bne _r
        lda #166                        ; 166 frames = about 3.3 s per line
        sta lift
        bne _one
_up     cmp #>RISE+FADE                 ; high byte of (RISE + FADE): in 64tass ">" applies to the whole sum
        bcs _down
        lda t                   ; and then it does rise
        and #15
        bne +
        lda bright
        cmp #106
        bcs +
        inc bright
+       lda t
        and #31
        bne +
        lda open
        beq +
        dec open
+       lda t
        and #7
        bne _r
        lda top
        cmp #50+34                      ; highest position: stop rising
        bcc _r
        bcs _one
; Night: dim up to 128 again, open the gaps to 40 (no sun).
_down   lda t                   ; the gaps open wide, the night comes back
        and #3
        bne _r
        lda dim
        bmi +
        inc dim
+       lda t
        and #7
        bne _r
        lda open
        cmp #40
        bcs _r
        inc open
        rts
; Move the sun up one line. The "has sprites" flags move with it: set st at the
; new top line, clear it just below the new bottom (84 lines down). The two top
; sun colours are shifted so no old colour is left behind.
_one    dec top                 ; one line up: one flag more above, one less below
        lda top
        sec
        sbc #50
        tax
        lda #6
        sta st,x
        lda sun+1,x
        sta sun,x
        lda sun+2,x
        sta sun+1,x
        txa
        clc
        adc #84
        bcs _r
        cmp #200
        bcs _r
        tax
        lda #0
        sta st,x
_r      rts
; ---- the sky: bands of light that climb ----
; heaven: sky colour of line x = ramp[grad[x] + bright + band[x + offset]],
; with the band offset growing with time, so light bands move. To dim for the
; night the ramp pointer is moved DOWN by "dim": it then reads the 256 zero
; bytes before the ramp (black). Half of the 140 lines per call.
heaven  lda t+1
        lsr a
        lda t
        ror a
        lsr a
        lsr a
        and #63
        clc
        adc #<band
        sta _w+1
        lda bright
        sta _v+1
        lda #0                          ; 16 bit: ramp - dim
        sec
        sbc dim
        sta _x+1
        lda #>ramp
        sbc #0
        sta _x+2
        ldx #H/2-1
        ldy #255
        lda t
        and #2
        beq +
        ldx #H-1
        ldy #H/2-1
+       sty i
-       lda grad,x
        clc
_v      adc #0                          ; operand = brightness
_w      adc band,x                      ; operand low byte = band phase
        tay
_x      lda ramp,y                      ; operand = ramp minus dim
        sta sky,x
        dex
        cpx i
        bne -
        rts
; ---- the sea: the sky upside down, darker, and never still ----
; water: lines H (140) to 199. Take a sky line from above, 1.5 times the depth
; below the horizon away, moved by a ripple table that scrolls, and map its
; colour to a darker one.
water   lda t
        lsr a
        lsr a
        and #63
        sta _r+1
        ldx #H
-       txa
        sec
        sbc #H
        sta i
        asl a
        bcs +
        adc i
        ror a                   ; one and a half lines of sky for a line of sea
+       clc
_r      adc rip,x                       ; operand = ripple phase
        eor #$ff
        sec
        adc #H-1
        bcs +
        lda #0
+       tay
        lda sky,y
        tay
        lda dark,y
        sta sky,x
        inx
        cpx #200
        bne -
        rts
; ---- the sun: gaps that sink through it, and glitter on the water ----
; disc: write the sun colour of the 84 lines the sprites cover. Above the
; horizon a line is sun if duty[y] + open <= stripe[y + phase], otherwise it gets
; the sky colour (a gap). The phase makes the gaps sink. Below the horizon the
; line is sun only where the ripple table is large enough: the reflection.
disc    lda t
        lsr a
        lsr a
        eor #$ff
        and #15
        eor #15
        sta _p+1                        ; operand = stripe phase
        lda t
        lsr a
        and #63
        sta _g+1                        ; operand = ripple phase
        lda open
        sec
        sbc #7
        cmp #9
        bcs +
        lda #9
+       sta _h+1                        ; operand = how much reflection
        lda top
        sec
        sbc #49                         ; first line of the sprites (top - 50 + 1)
        tax
        ldy #0
-       cpx #H                          ; reached the horizon
        bcs _sea
        lda duty,y
        clc
        adc open
_p      cmp stripe,y
        beq _full
        bcc _full
        lda sky,x
        sta sun,x
        jmp _n
_full   lda suncol,y
        sta sun,x
_n      inx
        iny
        cpy #84
        bne -
        rts
_sea    cpx #200
        bcs _done
_g      lda rip,x
_h      cmp #9
        lda sky,x
        bcc +
        lda suncol,y
+       sta sun,x
        inx
        iny
        cpy #84
        bne _sea
_done   rts
xpos    .byte 24+112,24+136,24+160,24+184  ; X of the four sprite columns
