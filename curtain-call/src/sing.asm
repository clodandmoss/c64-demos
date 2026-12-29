; ============================================================================
; curtain-call/sing.asm : the choir. Singing without samples, by formant
; synthesis. Included by main.asm (and by t1.asm). sinit once, sing once per
; frame. Data: build/score.inc (from score.py). Zero page: zp.inc.
;
; A vowel = a buzz (saw waves) with 2-3 loud places in the spectrum (formants).
;  SID: each of the three chips has one band-pass filter. SID 1's cutoff is
;       formant 1, SID 2's formant 2, SID 3's formant 3. The chip volume
;       ($d418 low nibble) is the strength of that formant.
;  FM:  per singer two OPL channels. The modulator runs at the pitch, the
;       carrier at the multiple of the pitch closest to the formant.
;  Hiss (s, t, f, k ...): noise on voice 3 of SID 2 and 3, not filtered.
; Values slide halfway to their target every frame, which makes the glides
; between sounds.
; ============================================================================
; The choir. One set of formants for four voices: SID 1 is the first formant, SID 2 the second, SID 3 the third with the
; other half of the hiss. FM sings the same: each voice has two carriers at the multiple of its pitch nearest to a formant
; fmw: write OPL register A with value Y ($df40 address, $df50 data), then
; wait a few cycles.
fmw     sta $df40               ; A = register, Y = value
        nop
        nop
        sty $df50
        ldy #3
-       dey
        bne -
        rts
; sinit: reset SIDs, set envelopes, filters, FM patches, event pointer.
; NOTE (observed, not changed): the loop below runs only once (X = 6, then
; negative). It writes $d40b/$d40c (+SID 2, 3), not $d405/$d406. The later
; lines set voices 2 and 3; voice 1 of all three SIDs keeps AD = SR = 0, so
; with sustain level 0 it is silent while gated.
sinit   ldx #$18                        ; all registers of the three SIDs to 0
        lda #0
-       sta $d400,x
        sta $d420,x
        sta $d440,x
        dex
        bpl -
        ldx #7                  ; all voices held, the volume does the rest
; Loop runs for X = 7 (voice 2) and X = 0 (voice 1); voice 3 is set below. Was ldx #6 until
; 2026-12-25, which skipped voice 1 of all three SIDs (AD = SR = 0, silent).
-       lda #$20
        sta $d405,x                     ; (value for AD)
        sta $d425,x
        sta $d445,x
        lda #$f6                        ; (value for SR)
        sta $d406,x
        sta $d426,x
        sta $d446,x
        txa
        sec
        sbc #7
        tax
        bpl -
        lda #$20                        ; AD of voice 2, attack 2 ...
        sta $d40c
        sta $d42c
        sta $d44c
        sta $d413                       ; ... and of SID 1 voice 3
        lda #$f6
        sta $d40d                       ; SR: sustain 15, release 6
        sta $d42d
        sta $d44d
        sta $d414
        lda #$00                        ; SID 2 / SID 3 voice 3 AD = 0 (hiss: instant attack)
        sta $d433
        sta $d453
        lda #$f7                ; band filter for the voices, the hiss goes past it  ; $d417: resonance 15, filter voices 1-3 of SID 1
        sta $d417
        lda #$f3                        ; SID 2 and 3: filter voices 1-2 only, voice 3 (hiss) bypasses
        sta $d437
        sta $d457
; FM register/value pairs, ends at a zero register
        ldx #0
-       lda _fm,x
        beq +
        ldy _fm+1,x
        jsr fmw
        inx
        inx
        bne -
+       lda #<events                    ; start of the event list
        sta evp
        lda #>events
        sta evp+1
        lda #1
        sta evd
        lda #255                        ; the first event increments this to 0
        sta syl
        lda #0
        sta singing
        rts
; modulator: pitch itself, carrier: the formant. Channels 0 to 7 the choir, 8 the bell
; $01 = $20 waveform select on, $08 = 0, $bd = $40 deep vibrato
_fm     .byte 1,$20, 8,0, $bd,$40
; 8 choir channels: modulator (mult 1, vib, TL 38), carrier (silent TL 63)
        .for c in range(8)
        .byte $20+_mo[c],$61, $40+_mo[c],38, $60+_mo[c],$f0, $80+_mo[c],$0f, $43+_mo[c],63, $63+_mo[c],$80, $83+_mo[c],$07, $c0+c,2
        .endfor
        .byte $32,$04, $52,$1a, $72,$f3, $92,$f4, $35,$01, $55,$10, $75,$f2, $95,$f3, $c8,0  ; channel 8: the bell
        .byte 0
_mo     = [0,1,2,8,9,10,16,17]          ; modulator operator slot of channels 0-7, carrier is +3
mo      .byte _mo

; sing: frame routine. Event = (sound | $80 if new syllable, frames).
sing    lda singing             ; once a picture
        bne +
        rts
+       dec evd                         ; frames left of this sound
        beq _ev
        jmp _gl
_ev     ldy #0
        lda (evp),y
        cmp #255                        ; $ff: end of the song
        bne +
        lda #0
        sta singing
        sta ta1                         ; amplitudes to 0: fade out
        sta ta2
        sta ta3
        inc evd
        jmp _gl
+       sta tmp
        and #$7f                        ; sound number
        sta ph
        iny
        lda (evp),y
        sta evd
        lda evp
        clc
        adc #2
        sta evp
        bcc +
        inc evp+1
+       lda tmp                         ; bit 7: new syllable
        bpl _same
        inc syl                 ; a new syllable: four notes
        ldx syl
; four notes (soprano, alto, tenor, bass) as indices into the note tables
        lda chord0,x
        sta nn
        lda chord1,x
        sta nn+1
        lda chord2,x
        sta nn+2
        lda chord3,x
        sta nn+3
        ldx #3
_n      ldy nn,x
        lda sfl,y                       ; SID frequency of this note
        sta frl,x
        lda sfh,y
        sta frh,x
        dex
        bpl _n
; FM channels 0-7: two per singer, pitch written with key on
        ldx #7                  ; pitch of the FM voices, the key stays down
_k      txa
        lsr a
        tay
        lda nn,y
        sta tmp2
        tay
        lda ffl,y
        tay
        txa
        ora #$a0
        jsr fmw
        ldy tmp2
        lda ffh,y
        tay
        txa
        ora #$b0
        jsr fmw
        dex
        bpl _k
; targets of the sliding values: three cutoffs, three volumes
_same   ldx ph
        lda pf1,x
        sta tf1
        lda pf2,x
        sta tf2
        lda pf3,x
        sta tf3
        lda pa1,x
        sta ta1
        lda pa2,x
        sta ta2
        lda pa3,x
        sta ta3
        ora ta1                         ; any formant audible?
        ora ta2
        beq +
        lda #$21                        ; saw + gate
        bne _v
+       lda #$01                ; no voice: the oscillators are cut off  ; gate without waveform
; voices 1-2 of SID 2 and 3
_v      sta $d424
        sta $d42b
        sta $d444
        sta $d44b
; SID 1: always saw, its volume does the muting
        lda #$21
        sta $d404
        sta $d40b
        sta $d412
        lda pno,x               ; hiss  ; noise level of this sound (0 = no hiss)
        sta noi
        beq _q
; level becomes the sustain nibble, release 3
        asl a
        asl a
        asl a
        asl a
        ora #3
        sta $d434                       ; SR of voice 3 on SID 2 and 3
        sta $d454
        lda pnf,x
        sta $d42f                       ; noise pitch = its colour (frequency high byte)
        sta $d44f
        lda #$81                        ; noise + gate
        bne +
_q      lda #$80                        ; noise, gate off
+       sta $d432
        sta $d452
        lda pmo,x                       ; mouth shape for the stage
        sta mouth
; p1 -> mul1 row of this sound, p2 -> mul2 row (one byte per note)
        lda mull,x              ; multiples of the pitch: a row for each sound
        sta p1
        clc
        adc #<(mul2-mul1)
        sta p2
        lda mulh,x
        sta p1+1
        adc #>(mul2-mul1)
        sta p2+1
        ldx #3
; for singer X: carrier multiple of channel 2X (formant 1) and 2X+1 (formant 2)
_m      ldy nn,x
        lda (p2),y
        pha
        lda (p1),y
        ora #$60                        ; + sustain and vibrato bits
        pha
        txa
        asl a
        tay
        lda mo,y                        ; $20 + modulator slot + 3 = carrier register $2x
        ora #$20
        clc
        adc #3
        sta tmp
        lda mo+1,y
        clc
        adc #$23
        sta tmp2
        pla
        tay
        lda tmp
        jsr fmw
        pla
        ora #$60
        tay
        lda tmp2
        jsr fmw
        dex
        bpl _m
; every picture: slide halfway to where the sound should be
; _gl: cf = cf + (tf - cf) / 2 for cutoff 1-3 and volume 1-3
_gl     ldx #5
_g      lda tf1,x
        sec
        sbc cf1,x
        bcs +
        sec                             ; negative difference: arithmetic shift right (carry = sign)
        ror a
        bmi _ad
+       lsr a
        adc #0                          ; round up
_ad     clc
        adc cf1,x
        sta cf1,x
        dex
        bpl _g
        lda cf1                         ; $d416: cutoff high byte, SID 1, 2, 3
        sta $d416
        lda cf1+1
        sta $d436
        lda cf1+2
        sta $d456
        lda cf1+3
        ora #$20
        sta $d418                       ; $d418: band pass + volume = formant 1 strength
; SID 2 and 3: volume at least the hiss level, or the hiss would vanish
        lda cf1+4
        cmp noi
        bcs +
        lda noi
+       ora #$20
        sta $d438
        lda cf1+5
        cmp noi
        bcs +
        lda noi
+       ora #$20
        sta $d458
; vibrato: add 0..30 to each pitch, different phase per singer, bass half
        inc vib                 ; every singer shakes a little, not together
        ldx #3
_vb     lda vib
        clc
        adc vph,x
        lsr a
        and #15
        tay
        lda vibt,y
        cpx #3
        bne +
        lsr a
+       clc
        adc frl,x
        sta fl,x
        lda frh,x
        adc #0
        sta fh,x
        dex
        bpl _vb
; soprano: SID 1 v1, SID 2 v1, SID 3 v2
        lda fl
        sta $d400
        sta $d420
        sta $d447
        lda fh
        sta $d401
        sta $d421
        sta $d448
        lda fl+1                        ; alto: SID 3 v1 only
        sta $d440
        lda fh+1
        sta $d441
        lda fl+2                        ; tenor: SID 1 v2, SID 2 v2
        sta $d407
        sta $d427
        lda fh+2
        sta $d408
        sta $d428
        lda fl+3                        ; bass: SID 1 v3
        sta $d40e
        lda fh+3
        sta $d40f
; FM carrier levels (register $40+) are written only when a volume changed:
; formant 1 -> even channels
        ldx cf1+3               ; FM levels, only when they change
        cpx ol1
        beq _l2
        stx ol1
        ldy atl,x
        sty tmp2
        ldx #6
-       ldy mo,x
        tya
        clc
        adc #$43
        ldy tmp2
        jsr fmw
        dex
        dex
        bpl -
_l2     ldx cf1+4                       ; formant 2 -> odd channels, 3 steps quieter
        cpx ol2
        beq _r
        stx ol2
        lda atl,x
        clc
        adc #3
        cmp #64
        bcc +
        lda #63
+       sta tmp2
        ldx #7
-       ldy mo,x
        tya
        clc
        adc #$43
        ldy tmp2
        jsr fmw
        dex
        dex
        bpl -
_r      rts
vph     .byte 0,9,21,14                 ; vibrato phase offset per singer
vibt    .byte 0,1,4,9,15,21,26,29,30,29,26,21,15,9,4,1  ; one half wave shape
atl     .byte 63,46,40,35,31,28,25,23,21,19,17,16,15,14,13,12  ; volume 0..15 -> OPL attenuation
mull    .byte <(mul1+range(64)*NOTES)   ; address of each sound's row in mul1
mulh    .byte >(mul1+range(64)*NOTES)
        .include "build/score.inc"
