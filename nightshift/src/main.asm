; NOTE: the whole visual program. Assembled by mk.sh into nightshift.prg.
; Includes build/tune.inc (player variable addresses), build/tune.prg (music, at $1000),
; build/data.asm and data2.asm (tables), build/bitmap.bin and sprites.bin.
;
; Picture: one multicolour bitmap that is drawn only once. Pixel pairs mean:
;   00 = $d021 (sky / water, changed per raster line by the interrupts)
;   01 = screen byte high nibble (window glass)
;   10 = screen byte low nibble (wall)
;   11 = colour RAM (trim: frames, snow, clock)
; So a window is switched by rewriting a few screen bytes, never the bitmap.
;
; Structure: two raster interrupts paint the per line colours and irq2 also calls
; the music. The main loop runs once per frame and does everything else.
; $01 = $35 (no BASIC, no KERNAL), VIC bank 3 ($c000-$ffff).
; Night Shift: one canal, 23:00 to 08:00, every lit window is a voice
        .cpu "6502i"
        .include "build/tune.inc"
; zero page
zi      = $02           ; irq scratch
ptr     = $04
p2      = $06
p3      = $08
t0      = $0a
t1      = $0b
t2      = $0c
frm     = $0d           ; frames not yet handled
cnt     = $0e
seed    = $0f
phase   = $10
rrow    = $11           ; row to recolour, 25 = idle
gwin    = $12           ; window to refresh, NW = idle
obar    = $13
snowing = $14
smoke   = $15
half    = $16
nfl     = $17           ; flakes in use
skset   = $18
skpos   = $19
skspd   = $1a
skcnt   = $1b
evi     = $1c
mink    = $1d
minh    = $1e
hourh   = $1f
aur     = $20           ; 0 off 1 on 2 fading
auh     = $21
aut     = $22
auc     = $23
stn     = $24
stk     = $25
txt     = $26           ; 0 idle, else 1 title 2 morning
txc     = $27
moon    = $28
moonk   = $29
act     = $2a           ; sprite actor 0 none 1 cat 2 bike 3 star 4 birds
ax      = $2b
axh     = $2c
ak      = $2d
af      = $2e
p4      = $30
col     = $32
NFL     = 44
; number of snow/smoke particles
SCR     = $c000
; screen RAM in VIC bank 3
SPR     = $f8

; BASIC stub "2026 SYS18944": 18944 = $4A00.
* = $0801
        .word +, 2026
        .null $9e, "18944"
+       .word 0

; The music PRG, skipping its 2 byte load address.
* = $1000
        .binary "build/tune.prg", 2
; tuneend marks the end of the music. The code used to start at $4800 and overwrote the last
; 341 bytes of the tune (fixed 2026-12-25); .cerror stops the build if that ever happens again.
tuneend
        .cerror tuneend > $4a00, "tune runs into the code ", tuneend

; Startup: interrupts and screen off.
* = $4a00
start   sei
        cld
        ldx #$ff
        txs
        lda #$7f
        sta $dc0d               ; disable CIA timer interrupts
        sta $dd0d
        lda $dc0d               ; reading clears a pending flag
        lda $dd0d
        lda #0
        sta $d011
        sta $d020
        sta $d021
        sta $d015
        lda #$35                ; all RAM except I/O: makes $e000-$ffff usable and lets the CPU own the vectors
        sta $01
        ; Copy 8 KB bitmap from $a000 to $e000. Self-modifying: _s+2 and _d+2 are the high
        ; bytes of the two addresses in the loop, incremented once per page. $20 pages.
        ldx #0          ; picture below the KERNAL
        ldy #$20
_s      lda bitmap,x
_d      sta $e000,x
        inx
        bne _s
        inc _s+2
        inc _d+2
        dey
        bne _s
        ; Clear zero page $02..$2f.
        ldx #$2d
        lda #0
-       sta $02,x
        dex
        bpl -
        ldx #0
        txa
-       sta $d400,x
        inx
        cpx #$60                ; 3 SIDs x 32 bytes
        bne -
        ldx #0
-       lda #0
        sta wcol,x
        sta level,x
        sta fmask,x
        inx
        bne -
        lda #$ff
        sta obar
        sta minh
        lda #45-1               ; minute hand: 45 - 1, the first clock tick makes it 45
        sta mink
        lda #1
        sta minc
        lda #22*5-55    ; 22:45 on a 12 hour dial  ; NOTE: 55 is the 11 o'clock position; 22:45 would be 53. See README.
        sta hourh
        lda #$5a
        sta seed
        ; First sky: copy set 0 to the line colour table without a dissolve.
        ldx #0          ; first sky at once
-       lda sets,x
        sta skyc,x
        inx
        cpx #NL
        bne -
        ; $13 = multicolour mode, x scroll 3: the neutral value for the water lines.
        ldx #55
-       lda #$13
        sta wob,x
        dex
        bpl -
        ; Screen and colour RAM start: everything black, trim colour white.
        ldx #0          ; colours of the sky cells, black land
-       lda #0
        sta SCR,x
        sta SCR+$100,x
        sta SCR+$200,x
        sta SCR+$2e8,x
        lda #1
        sta $d800,x
        sta $d900,x
        sta $da00,x
        sta $dae8,x
        inx
        bne -
        ; Colour all 25 rows now (recol does one row per call).
        lda #0
        sta rrow
        sta phase
-       jsr recol
        lda rrow
        cmp #25
        bne -
        lda #NW
        sta gwin
        jsr spinit
        jsr hands
        lda #0
        jsr $1000               ; p_init of the music
        ; Set the IRQ and NMI vectors directly in RAM ($fffe / $fffa).
        lda #<irq1
        sta $fffe
        lda #>irq1
        sta $ffff
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #1
        sta $d01a               ; $d01a: enable the raster interrupt
        sta $d019               ; $d019: clear a pending one
        lda #$3b
        sta $d011               ; $3b = bitmap mode, display on, 25 rows, yscroll 3
        lda #$13
        sta $d016               ; $13 = multicolour on, xscroll 3
        lda #$08        ; screen $c000, bitmap $e000
        sta $d018
        lda $dd00
        and #$fc
        sta $dd00               ; $dd00 bits 0-1 = 00: VIC bank 3
        lda #46
        sta $d012
        lda #0
        sta frm
        cli

; Main loop. frm is incremented by irq2 once per frame; if a pass took too long the
; loop catches up without waiting.
loop    lda frm
        beq loop
        dec frm
        .if DEBUG
        lda frm
        beq +
        inc late
        lda $d020
        and #$0f
        cmp #2
        beq +
        lda #5          ; green border: a picture frame came late
        sta $d020
+
        .endif
        inc cnt
        jsr clock
        jsr newbar
        jsr events
        jsr voices
        jsr flakes
        jsr sky
        jsr water
        lda rrow
        cmp #25
        beq +
        jsr recol
+       jsr refresh
        jsr aurora
        jsr stars
        jsr text
        jsr moons
        jsr actor
        jmp loop

; RESTORE key does nothing.
nmi     rti
        .if DEBUG
; DEBUG only: shows bar, row, frame and the raster line where the music overran,
; as 7 colour bands in the border (read the values off the screen).
stuck   sta sv+4
        lda pbar
        sta sv
        lsr a
        lsr a
        lsr a
        lsr a
        sta sv+1
        lda prow
        sta sv+2
        lsr a
        lsr a
        lsr a
        lsr a
        sta sv+3
        lda pframe
        sta sv+5
        lda sv+4
        lsr a
        lsr a
        lsr a
        lsr a
        sta sv+6
_o      ldx #0
_l      lda svl,x
-       cmp $d012
        bne -
        lda sv,x
        sta $d020
        inx
        cpx #7
        bne _l
        jmp _o
sv      .fill 7
svl     .byte 40,70,100,130,160,190,220
        .endif

; irq1: starts at line 46. For display lines 51..146 wait for the line and set the
; background colour from skyc. Unrolled (.for) so every line costs the same.
; The CPU stays inside this interrupt for all 96 lines.
; --- raster: sky and water, colour changes hidden in the border --------------
irq1    pha
        txa
        pha
        tya
        pha
        .for n := 0, n < 96, n += 1
        lda skyc+n
        ldx #51+n
-       cpx $d012
        bne -
        sta $d021
        .next
        lda #<irq2
        sta $fffe
        lda #>irq2
        sta $ffff
        lda #193
        sta $d012
        asl $d019
        pla
        tay
        pla
        tax
        pla
        rti

; irq2: at line 193. Lines 195..250 are water: x scroll from wob (ripple) and
; background colour from the second part of skyc. Then black, music, next irq1.
irq2    pha
        txa
        pha
        tya
        pha
        .for n := 0, n < 56, n += 1
        lda skyc+96+n           ; index 96+: the 56 water colours
        ldx wob+n
        ldy #195+n
-       cpy $d012
        bne -
        stx $d016               ; $d016 bits 0-2 = horizontal fine scroll
        sta $d021
        .next
        lda #$13
        ldy #252
-       cpy $d012
        bne -
        sta $d016
        lda #0
        sta $d021
        lda #<irq1
        sta $fffe
        lda #>irq1
        sta $ffff
        lda #46
        sta $d012
        asl $d019               ; $d019: acknowledge the raster interrupt
        inc frm
        jsr $1003               ; music play: runs in the lower border and vertical blank
        .if DEBUG
        ; DEBUG: the music must end before line 44, or irq1 would be late.
        lda $d011       ; red border for good: music ran into the sky lines
        bmi +
        lda $d012
        cmp #44
        bcc +
        cmp #250
        bcs +
        jmp stuck       ; stop and show when it happened
+
        .endif
        pla
        tay
        pla
        tax
        pla
        rti

; Random byte: 8 bit shift register XOR frame counter, used as index into rnd.
rand    lda seed
        asl a
        bcc +
        eor #$1d
+       sta seed
        eor cnt
        tax
        lda rnd,x
        rts

; Story clock: 24 frames = one minute, so one bar (90 frames) is a bit under 4 minutes
; and 16 bars are one hour. The hands are one sprite made by OR-ing two of 60
; pre-drawn shapes.
; --- clock hands, one minute per 24 frames -------------------------------------
clock   dec minc
        beq +
        rts
+
        lda #24
        sta minc
        inc mink
        lda mink
        cmp #60
        bcc +
        lda #0
        sta mink
+       lda mink
        ; A = minute / 12 remainder; the hour hand steps when it is 0 (5 steps per hour).
        ldx #0          ; hour hand moves every 12 minutes
-       cmp #12
        bcc +
        sbc #12
        inx
        bne -
+       cmp #0
        bne hands
        cpx #0                  ; NOTE: this branch goes to the next instruction either way, no effect
        beq _h
_h      inc hourh
        lda hourh
        cmp #60
        bcc hands
        lda #0
        sta hourh
; Build the sprite at $c400: minute hand shape OR hour hand shape, 63 bytes.
hands   ldx mink
        lda hml,x
        sta p2
        lda hmh,x
        sta p2+1
        ldx hourh
        lda hhl,x
        sta p3
        lda hhh,x
        sta p3+1
        ldy #62
-       lda (p2),y
        ora (p3),y
        sta $c400,y
        dey
        bpl -
_x      rts
; Address tables of the 60 + 60 shapes (63 bytes each).
hml     .byte <(hm+63*range(60))
hmh     .byte >(hm+63*range(60))
hhl     .byte <(hh+63*range(60))
hhh     .byte >(hh+63*range(60))

; Once per bar (player's bar counter changed): read which of the 18 voices are
; active in this bar (litb0..2) and run the story event for this bar, if any.
; --- new bar: which voices are awake, story ------------------------------------
newbar  lda pbar
        cmp obar
        beq _x
        sta obar
        cmp #$ff
        beq _x
        tay
        lda litb0,y
        sta t0
        lda litb1,y
        sta t1
        lda litb2,y
        sta t2
        ; Spread the 18 bits into vlit, one byte per voice.
        ldx #0
-       lsr t2
        ror t1
        ror t0
        lda #0
        rol a
        sta vlit,x
        inx
        cpx #18
        bne -
        ; Story table: compare the bar with sbar. On a match push routine-1 and RTS into it
        ; (jump table through the stack), A = argument.
        ldx #0
-       lda sbar,x
        beq _x
        cmp obar
        bne +
        lda sadh,x
        pha
        lda sadl,x
        pha
        lda sarg,x
_x      rts
+       inx
        bne -
; bar, routine, argument. Ends at the 0 in sbar. Hour h starts at bar 4 + 16h.
; bar, routine, argument
sbar    .byte 1,3,8,15,18,62,60,66,70,75,83,84,79,85,99,101,102,107,111,114,116,125,128,130,145,147,156,159,0
sarg    .byte 1,1,0,1,1,2,0,0,0,1,0,0,3,1,0,4,1,0,1,5,0,0,2,6,3,7,0,2
sadl    .byte <(s_text-1),<(s_text2-1),<(s_bike-1),<(s_sky-1),<(s_snow-1),<(s_sky-1),<(s_snow-1),<(s_star-1),<(s_moon-1),<(s_cat-1),<(s_shoot-1),<(s_nop-1),<(s_skyf-1),<(s_aur-1),<(s_aur-1),<(s_sky-1),<(s_smoke-1),<(s_bike-1),<(s_phase-1),<(s_sky-1),<(s_unst-1),<(s_smoke-1),<(s_phase-1),<(s_sky-1),<(s_phase-1),<(s_sky-1),<(s_bird-1),<(s_text-1)
sadh    .byte >(s_text-1),>(s_text2-1),>(s_bike-1),>(s_sky-1),>(s_snow-1),>(s_sky-1),>(s_snow-1),>(s_star-1),>(s_moon-1),>(s_cat-1),>(s_shoot-1),>(s_nop-1),>(s_skyf-1),>(s_aur-1),>(s_aur-1),>(s_sky-1),>(s_smoke-1),>(s_bike-1),>(s_phase-1),>(s_sky-1),>(s_unst-1),>(s_smoke-1),>(s_phase-1),>(s_sky-1),>(s_phase-1),>(s_sky-1),>(s_bird-1),>(s_text-1)
; Story routines.
s_nop   rts
s_text  sta txt                 ; 1 = title, 2 = good morning
        lda #0
        sta txc
        rts
s_text2 rts
; New sky set A: s_sky dissolves one line per 4 frames, s_skyf one per 2.
s_sky   sta skset
        lda #4
        bne +
s_skyf  sta skset
        lda #2
+       sta skspd
        sta skcnt
        lda #0
        sta skpos
        rts
s_snow  sta snowing             ; snow on/off
        cmp #0
        beq +
        lda #0
        sta nfl
+       rts
s_smoke sta smoke
        rts
s_star  lda #1                  ; stars come
        sta stk
        rts
s_unst  lda #2                  ; stars leave
        sta stk
        rts
s_moon  lda #1
        sta moon
        lda #0
        sta moonk
        rts
; New phase (0 night, 1 before dawn, 2 dawn, 3 day): recolour all rows and windows,
; spread over the next frames.
s_phase sta phase
        lda #0
        sta rrow
        sta gwin
        rts
; Aurora: A = 1 start (rises), 0 = fade.
s_aur   cmp #0
        bne +
        lda #2
        sta aur
        rts
+       lda #1
        sta aur
        lda #0
        sta auh
        sta auc
        jmp aupat
; Sprite actors: set which one is active and reset its counters.
s_cat   lda #1
        jmp setact
s_bike  lda #2
        jmp setact
s_shoot lda #3
        jmp setact
s_bird  lda #4
setact  sta act
        lda #0
        sta ax
        sta axh
        sta ak
        sta af
        rts

; Windows that are not voices: a fixed plan (bar, row, window, colour) sorted by time.
; Colour $f0 marks a television: it joins the tvw list and flickers from then on.
; --- other windows ---------------------------------------------------------------
events  ldy evi
        lda evbar,y
        cmp pbar
        bcc _do
        bne _tv
        lda prow
        cmp evrow,y
        bcc _tv
_do     lda pbar
        cmp #$ff
        beq _tv
        lda evcol,y
        cmp #$f0
        bne +
        ldx tvn
        lda evwin,y
        sta tvw,x
        inc tvn
        lda #14
+       pha
        ldx evwin,y
        ldy #0
; A colour of 0 removes the window from the television list.
-       cpy tvn         ; switched off television
        beq +
        pla
        pha
        bne +
        txa
        cmp tvw,y
        bne _n
        lda #0
        sta tvw,y
_n      iny
        bne -
+       pla
        jsr setwin
        inc evi
        rts
; No event due: every 8th frame one random television changes colour.
_tv     lda cnt
        and #$07
        bne _x
        jsr rand
        and #$07
        cmp tvn
        bcs _x
        tay
        ldx tvw,y
        beq _x
        stx t2
        jsr rand
        and #$07
        tay
        lda tvc,y
        ldx t2
        jmp setwin
_x      rts
tvc     .byte 14,14,3,6,14,3,4,12

; setwin: recolour window X only if the colour changes. winput: same without the
; check; A = 0 means "dark", taken from the phase's glass colour.
; Window X to colour A (0 = dark), keeps X
setwin  cmp wcol,x
        bne +
        rts
+       sta wcol,x
winput  cmp #0
        bne +
        ldy phase
        lda phglass,y
+       tay
        ; col = glass colour in the high nibble (pair 01); col+1 = its reflection colour.
        asl a
        asl a
        asl a
        asl a
        sta col
        lda wdark,y
        sta col+1
        ; Each window has a list of screen addresses: glass cells, 0, reflection cells, 0.
        lda wllo,x
        sta ptr
        lda wlhi,x
        sta ptr+1
        stx t0
        ldy #0
        jsr _put
        lda col+1
        sta col
        jsr _put
        ldx t0
_x      rts
; Walk one address list: keep the wall nibble, replace the high nibble.
_put    lda (ptr),y
        sta p2
        iny
        ora (ptr),y             ; both address bytes 0 = end of list
        beq _e
        lda (ptr),y
        sta p2+1
        iny
        ldx #0
        lda (p2,x)
        and #$0f
        ora col
        sta (p2,x)
        jmp _put
_e      iny
        rts
; reflection colour of a window, high nibble
wdark   .byte $00,$70,$90,$e0,$60,$b0,$00,$80,$90,$00,$20,$00,$b0,$50,$60,$c0

; Voice windows. ptrig is set by the player on each new SID or FM note.
; level = how many frames of flash are left: bright for the first frames, then a
; medium colour, then the base colour while the voice is active in this bar.
; --- voices: a note flashes its window ---------------------------------------------
voices  ldx #17
_l      lda ptrig,x             ; player trig flag, one per track
        beq +
        lda #0
        sta ptrig,x
        lda #16
        cpx #16                 ; tracks 16/17 are the tower bell: longer flash
        bcc _s
        lda #48
_s      sta level,x
+       lda level,x
        beq _base
        dec level,x
        cmp #13                 ; first frames of the flash
        bcc _mid
        lda vhit,x
        bne _set
_mid    lda vmid,x
        bne _set
_base   lda vlit,x
        beq _off
        lda phase               ; phase 3 = day: all windows off
        cmp #3
        beq _off
        lda vbase,x
        bne _set
_off    cpx #16         ; clock and tower never sleep before day
        bcc +
        lda phase
        cmp #3
        beq +
        lda vbase,x
        bne _set
+       lda #0
_set    stx t1
        ldy vwin,x              ; window number of this voice
        cmp wcol,y
        beq _n
        pha
        tya
        tax
        pla
        jsr setwin
        ldx t1
_n      dex
        bpl _l
        rts

; Set wall and trim colours of row rrow from the class map and the current phase.
; clsmap byte: bits 0-3 wall class, bit 6 water, bit 7 sky.
; --- recolour one screen row per frame ----------------------------------------------
recol   ldx rrow
        lda rowlo,x
        sta p2
        sta p3
        lda rowhi,x
        sta p2+1
        clc
        adc #$d8-$c0            ; same offset in colour RAM
        sta p3+1
        ; ptr = clsmap + 40 * row: derived from the screen address.
        lda p2
        clc
        adc #<(clsmap-$c000)
        sta ptr
        lda p2+1
        adc #>(clsmap-$c000)
        sta ptr+1
        ; t2 = phase * 9: the tables hold 9 wall classes per phase.
        lda phase
        asl a
        asl a
        asl a
        clc
        adc phase
        sta t2
        ldy #39
_l      lda (ptr),y
        bmi _n
        cmp #$40                ; carry = water (class byte >= $40)
        and #$0f
        php
        clc
        adc t2
        tax
        lda phwall,x
        plp
        bcc +
        lda phwat,x
+       sta t0
        lda (p2),y
        and #$f0
        ora t0
        sta (p2),y
        ldx phase
        lda phtrim,x
        sta (p3),y
        jmp _m
_n      lda #$f0        ; sky: star colour, no pattern
        sta (p2),y
_m      dey
        bpl _l
        inc rrow
        rts
rowlo   .byte <($c000+40*range(25))
rowhi   .byte >($c000+40*range(25))

; Dark windows take the new glass colour, one per frame
refresh ldx gwin
        cpx #NW
        bcs _x
        inc gwin
        lda wcol,x
        jmp winput
_x      rts

; Sky transition: every skcnt frames copy one line of the new set into skyc.
; perm is a shuffled line order, so the sky dissolves instead of wiping.
; --- sky dissolves line by line to the next hour ----------------------------------------
sky     lda skspd
        beq _x
        dec skcnt
        bne _x
        sta skcnt
        ldx skset
        lda setlo,x
        sta ptr
        lda sethi,x
        sta ptr+1
        ldx skpos
        ldy perm,x
        lda (ptr),y
        sta skyc,y
        inx
        stx skpos
        cpx #NL
        bne _x
        lda #0
        sta skspd
_x      rts

; Water: each frame half of the 56 wob entries get a new x scroll from a sine.
; --- water moves, half of the lines per frame ----------------------------------------------
water   lda cnt
        and #1
        tax
        lda cnt
        lsr a
        sta t0
-       txa
        asl a
        asl a
        clc
        adc t0
        tay
        lda wsin,y
        cpx #18
        bcs +
        lsr a           ; calmer near the quay
        adc #1
+       ora #$10
        sta wob,x
        inx
        inx
        cpx #56
        bcc -
        rts

; Particles (snow or chimney smoke), single pixels EOR-ed into the sky bitmap, so
; drawing the same pixel again erases it. Half of them move each frame.
; --- snow and smoke: EOR dots in the sky -------------------------------------------------------
flakes  lda snowing
        beq +
        lda cnt
        and #$0f
        bne +
        lda nfl
        cmp #NFL
        bcs +
        inc nfl
+       lda cnt
        and #1
        tax
_l      cpx #NFL
        bcc +
        rts
+       lda fmask,x
        bne +
        jmp _new
+
        ; Erase at the old address.
        lda flo_,x
        sta ptr
        lda fhi_,x
        sta ptr+1
        ldy #0
        lda (ptr),y
        eor fmask,x
        sta (ptr),y
        ; New x = x + sway (-1, 0, +1), wrap at 160.
        lda fy,x
        clc
        adc cnt
        tay
        lda sway,y
        clc
        adc fx,x
        cmp #160
        bcc +
        lda #0
+       sta fx,x
        lda fk,x
        bmi _up
        ; 8.8 fixed point fall; die below the screen or on a roof (top = first drawn line).
        lda fyl,x
        clc
        adc fsp,x
        sta fyl,x
        lda fy,x
        adc #0
        bcs _dead
        sta fy,x
        ldy fx,x
        cmp top,y
        bcs _dead
; Plot: address from ylo/yhi + xlo/xhi, pair mask from x & 3.
_plot   ldy fy,x
        lda ylo,y
        sta t0
        lda yhi,y
        sta t1
        ldy fx,x
        lda xmask,y
        sta fmask,x
        lda xlo,y
        clc
        adc t0
        sta ptr
        sta flo_,x
        lda xhi,y
        adc t1
        sta ptr+1
        sta fhi_,x
        ldy #0
        lda (ptr),y
        eor fmask,x
        sta (ptr),y
_next   inx
        inx
        jmp _l
; Smoke rises one line every other pair of frames until line fsp.
_up     lda cnt         ; smoke
        and #2
        bne _plot
        dec fy,x
        lda fy,x
        cmp fsp,x
        bcs _plot
_dead   lda #0
        sta fmask,x
        beq _next
; Spawn a new particle.
_new    lda snowing
        beq _smk
        cpx nfl
        bcs _next
        stx t2
        jsr rand
        lsr a           ; 0..255 to 0..158  ; x = 0.625 * random byte, 0..158
        sta t0
        lsr a
        lsr a
        adc t0
        ldx t2
        sta fx,x
        jsr rand2
        ora #$60
        sta fsp,x
        lda #0
        sta fy,x
        sta fk,x
        beq _plot
_smk    lda smoke
        beq _next
        cpx #14                 ; only the first 7 slots of each half are used for smoke
        bcs _next
        stx t2
        jsr rand
        ldx t2
        cmp #20
        bcs _next
        lda #45                 ; chimney position
        sta fx,x
        lda #37
        sta fy,x
        lda #$80
        sta fk,x
        jsr rand2
        and #$0f
        adc #6
        sta fsp,x
        jmp _plot
rand2   stx t2
        jsr rand
        ldx t2
        cmp #0
        rts

; Aurora: each sky cell gets a fixed dither pattern (pair 10) once; after that only
; the screen nibbles move, which is cheap: 1 byte per cell.
; --- aurora: dither pattern in the sky cells, colour follows a moving edge --------------------------
; aupat EORs the pattern into the top aulim[col] cells of every column; calling it
; again removes it. $140 = 320 bytes per character row.
aupat   ldx #0          ; pattern on or off
_c      lda aulim,x
        beq _n
        sta t0
        txa
        asl a
        asl a
        asl a
        sta p2
        lda #$e0
        adc #0
        sta p2+1
_r      ldy #7
-       lda (p2),y
        eor aubits,y
        sta (p2),y
        dey
        bpl -
        lda p2
        clc
        adc #$40
        sta p2
        lda p2+1
        adc #1
        sta p2+1
        dec t0
        bne _r
_n      inx
        cpx #40
        bne _c
        rts
aubits  .byte $88,$20,$88,$22,$08,$22,$88,$22

; auh = how far it has come down (0..40). 5 columns are updated per frame.
aurora  lda aur
        beq _x
        cmp #2
        beq _fade
        lda auh
        cmp #40
        bcs _go
        lda cnt
        and #7
        bne _go
        inc auh
        bne _go
_fade   lda cnt
        and #3
        bne _go
        dec auh
        bne _go
        lda #0
        sta aur
        jmp aupat
_x      rts
_go     inc aut
        ldx auc
        ldy #5
        sty t2
; Edge row of column x = sum of three sines of x and time (arithmetic shifts).
_c      txa             ; edge height of the column from three sines
        asl a
        asl a
        sta t0
        asl a
        adc aut
        tay
        lda ausin,y
        cmp #$80
        ror a
        sta t1
        lda aut
        eor #$ff
        lsr a
        adc t0
        adc t0
        adc t0
        tay
        lda ausin,y
        cmp #$80
        ror a
        cmp #$80
        ror a
        clc
        adc t1
        sta t1
        lda aut
        lsr a
        lsr a
        adc t0
        tay
        lda ausin,y
        cmp #$80
        ror a
        clc
        adc t1
        cmp #$80
        ror a
        cmp #$80
        ror a
        cmp #$80
        ror a           ; about -14..14 to rows
        cmp #$80
        ror a
        sta t1
        ; row = edge + auh/4 - 4, one lower while track 0 plays.
        lda auh
        lsr a
        lsr a
        clc
        adc t1          ; lower edge row
        sec
        sbc #4
        sta t1
        lda level+0     ; the tune lifts it
        beq +
        inc t1
+       lda aulim,x
        beq _n
        sta t0
        stx auc
        lda #$c0
        sta p2+1
        stx p2
        ldy #0
        ; Colour of a cell = ramp[row - edge + 24]: white at the edge, fading upwards.
        lda #24
        sec
        sbc t1
        tax
_r      lda ramp,x
        bne +
        cpy #6          ; background below row 6 is blue
        bcc +
        lda #6
+       ora #$f0
        sty p4
        ldy #0
        sta (p2),y
        lda p2
        clc
        adc #40
        sta p2
        bcc +
        inc p2+1
+       ldy p4
        inx
        iny
        cpy t0
        bne _r
        ldx auc
_n      inx
        cpx #40
        bcc +
        ldx #0
+       dec t2
        beq +
        jmp _c
+       stx auc
        rts

; Stars: one pixel each (pair 01 = light grey in sky cells). Every 16 frames one
; appears (stk=1) or disappears (stk=2); between, random ones change colour.
; --- stars come one by one, twinkle, leave --------------------------------------------------------------
stars   lda stk
        beq _x
        lda cnt
        and #$0f
        bne _tw
        lda stk
        cmp #2
        beq _out
        ldx stn
        cpx #NSTAR
        bcs _tw
        inc stn
        jmp _flip
_out    ldx stn
        beq _x
        dex
        stx stn
_flip   lda stlo,x
        sta ptr
        lda sthi,x
        sta ptr+1
        ldy #0
        lda (ptr),y
        eor stmask,x
        sta (ptr),y
_x      rts
_tw     and #3
        bne _x
        jsr rand
        and #$3f
        cmp stn
        bcs _x
        pha
        jsr rand
        and #3
        tay
        pla
        tax
        lda sclo,x
        sta ptr
        lda schi,x
        sta ptr+1
        lda stcol,y
        sta t0
        ldy #0
        lda (ptr),y
        and #$0f
        ora t0
        sta (ptr),y
        rts
; light grey, white, grey, light grey
stcol   .byte $f0,$10,$c0,$f0

; Text: font columns EOR-ed into the bitmap, one column (4 pixels wide, 16 high,
; two cells) every 4 frames. EOR again removes the title.
; --- words in the sky, one column at a time -----------------------------------------------------------------
text    lda txt
        beq _x
        lda cnt
        and #3
        bne _x
        ldx txt
        ldy txc
        cpx #1
        bne _m
        cpy #title_n
        bcs _hold
        lda #<title
        ldx #>title
        jsr _src
        lda #<title_a
        ldx #>title_a
        bne _go
_m      cpy #morn_n
        bcs _end
        lda #<morn
        ldx #>morn
        jsr _src
        lda #<morn_a
        ldx #>morn_a
_go     sta p2
        stx p2+1
        lda txc
        asl a
        asl a
        asl a
        clc
        adc p2
        sta p2
        bcc +
        inc p2+1
+       ldy #7
-       lda (p2),y
        eor (ptr),y
        sta (p2),y
        dey
        bpl -
        lda ptr
        clc
        adc #8
        sta ptr
        bcc +
        inc ptr+1
+       lda p2
        clc
        adc #$40
        sta p2
        lda p2+1
        adc #1
        sta p2+1
        ldy #7
-       lda (p2),y
        eor (ptr),y
        sta (p2),y
        dey
        bpl -
        inc txc
_x      rts
_hold   lda pbar        ; title stays until the snow comes
        cmp #13
        bne _x
        lda txo
        bne _end
        inc txo
        lda #0
        sta txc
        rts
_end    lda #0
        sta txt
        rts
; ptr = font data + 16 * column.
_src    sta ptr
        stx ptr+1
        lda #0
        sta t0
        lda txc
        asl a
        asl a
        asl a
        asl a
        rol t0
        clc
        adc ptr
        sta ptr
        lda ptr+1
        adc t0
        sta ptr+1
        rts

; Sprites. spinit sets positions, pointers, colours.
; --- sprites: 0 clock, 1+2 moon, 3 star or bird, 4+5 cat or bike ----------------------------------------------
spinit  ldx #15
-       lda spos,x
        sta $d000,x
        dex
        bpl -
        lda #$00
        sta $d010
        sta $d017
        sta $d01c
        sta $d01d               ; $d01c = 0: all sprites single colour
        sta sprhi
        lda #$06
        sta $d01b               ; $d01b: moon sprites 1 and 2 behind the picture
        ldx #7
-       lda sptr,x
        sta SCR+$3f8,x
        lda scol,x
        sta $d027,x
        dex
        bpl -
        lda #1
        sta $d015
        rts
spos    .byte 239,93, 0,0, 0,0, 0,0, 0,174, 0,174, 0,0, 0,0
CP = ($c400-$c000)/64           ; sprite pointer = (address - bank base) / 64
sptr    .byte CP,CP+1,CP+2,CP+3,CP+4,CP+9,0,0
scol    .byte 0,12,15,1,8,15,0,0

; Moon: every 12 frames one step along a table path; two sprites (disc + craters).
moons   lda moon
        beq _x
        dec moonc
        bne _x
        lda #12
        sta moonc
        ldx moonk
        lda moony,x
        sta $d003
        sta $d005
        txa
        clc
        adc #60
        sta $d002
        sta $d004
        lda $d010
        and #$f9
        bcc +                   ; carry still from the adc above: 9th x bit
        ora #$06
+       sta $d010
        lda $d015
        ora #$06
        sta $d015
        inc moonk
        bne _x
        lda #0
        sta moon
        lda $d015
        and #$f9
        sta $d015
_x      rts

; Height for the cat and bike: street level, or the bridge arch table.
archy   lda axh         ; height of the street under the actor
        bne _r
        lda ax
        sec
        sbc #190
        bcc _f
        tay
        lda arch,y
        rts
_r      lda ax
        cmp #34
        bcs _f
        adc #66
        tay
        lda arch,y
        rts
_f      lda #174
        rts

; One sprite actor at a time.
actor   ldx act
        beq _x
        dex
        beq _cat
        dex
        bne +
        jmp _bike
+       dex
        beq _shoot
        jmp _birds
_x      rts
_off    lda $d015
        and #$07
        sta $d015
        lda #0
        sta act
        rts
; shooting star, 90 frames
_shoot  inc ak
        ldx ak
        cpx #80                 ; 80 steps (the comment above says 90)
        bcs _off
        txa
        asl a
        eor #$ff
        clc
        adc #225
        sta $d006
        txa
        clc
        adc #48
        sta $d007
        lda #CP+3
        sta SCR+$3fb
        lda #1
        sta $d02a
_on3    lda $d015
        ora #$08
        sta $d015
        rts
; cat walks to the bridge, sits, looks up, goes on
_cat    lda $d015
        ora #$10
        sta $d015
        lda #8
        sta $d02b
        lda #174
        sta $d009
        lda pbar
        cmp #79                 ; bars 79..86: the cat sits at x >= 150
        bcc _walk
        cmp #87
        bcs _walk
        lda ax
        cmp #150
        bcc _walk
        lda #CP+8
        bne _p4
_walk   lda cnt
        and #1
        bne _x
        inc ax
        bne +
        inc axh
+       lda ax
        ldx axh
        beq +
        cmp #90
        bcs _off
+       lsr a
        lsr a
        and #3
        clc
        adc #CP+4
_p4     sta SCR+$3fc
        jsr archy
        sta $d009
        lda ax
        sta $d008
        lda axh
        beq +
        lda #$10
+       sta t0
        lda $d010
        and #$ef
        ora t0
        sta $d010
        rts
; Bike: two sprites side by side, 4 animation frames, one pixel per frame.
_bike   lda $d015
        ora #$30
        sta $d015
        lda #15
        sta $d02b
        sta $d02c
        lda #174
        sta $d009
        sta $d00b
        inc ax
        bne +
        inc axh
+       lda ax
        ldx axh
        beq +
        cmp #92
        bcc +
        jmp _off
+       lsr a
        lsr a
        and #3
        asl a
        adc #CP+9
        sta SCR+$3fc
        adc #1
        sta SCR+$3fd
        jsr archy
        sta $d009
        sta $d00b
        lda ax
        sta $d008
        clc
        adc #24
        sta $d00a
        ldx #0
        lda axh
        adc #0
        beq +
        ldx #$20
; x MSB of the second sprite: bit 5 of $d010.
+       lda axh
        beq +
        txa
        ora #$10
        tax
+       stx t0
        lda $d010
        and #$cf
        ora t0
        sta $d010
        rts
; two gulls cross the morning
; Gulls: one sprite with a 3 shape wing flap, height from the water sine table.
_birds  lda cnt
        and #1
        beq +
        inc ax
        lda ax
        cmp #250
        bcc +
        jmp _off
+       lda ax
        clc
        adc #20
        sta $d006
        lda ax
        lsr a
        tax
        lda wsin,x
        asl a
        asl a
        adc #86
        sta $d007
        lda ax
        lsr a
        lsr a
        and #3
        tax
        lda flap,x
        sta SCR+$3fb
        lda #1
        sta $d02a
        jmp _on3
flap    .byte CP+17,CP+18,CP+19,CP+18

        ; Data and variables. NL = 152 sky lines (96 sky + 56 water).
        .include "build/data.asm"
NL = 152
minc    .byte 0
moonc   .byte 1
sprhi   .byte 0
txo     .byte 0
tvn     .byte 0
tvw     .fill 24
late    .byte 0
        ; Page aligned tables: indexed access costs no extra cycle.
        .align 256
wcol    .fill 256
level   .fill 256
fmask   .fill 256
flo_    = fmask+64              ; particle arrays share the fmask page
fhi_    = fmask+128
fk      = fmask+192
fx      .fill NFL
fy      .fill NFL
fyl     .fill NFL
fsp     .fill NFL
vlit    .fill 18
        .align 256
skyc    .fill 152
wob     .fill 56
codeend
        .cerror * > $a000, "code too big ", *  ; code and variables must end below the bitmap load address
* = $a000
bitmap  .binary "build/bitmap.bin"
* = $c400
        .binary "build/sprites.bin"
        .include "build/data2.asm"
        .cerror * > $d000, "tables too big ", *  ; stay below $d000 (I/O)
