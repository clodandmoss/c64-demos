; (Included at the end of sys.s. 'sound' is called once per frame from the interrupt.)
; SID 1 $d400 = Clod: v1+v2 song, v3 speech. SID 3 $d440 = Moss, same layout.
; SID 2 $d420 = nature: v1 sea, v2 rain, v3 short noises. $d436 = its filter cutoff.
; FM (OPL, SFX Sound Expander): $df40 = register, $df50 = data. Channels 0-2 slow hum, channel 3 bell.
; Sound: Clod on SID 1, Moss on SID 3, nature on SID 2, the island hums on FM
        .segment "BSS"
_sbuf:  .res 32                 ; two songs of 16 steps
_sgo:   .res 2                  ; steps to go
_spk:   .res 18                 ; two words, letters
_spkn:  .res 2                  ; letters to go
_sfx:   .res 1                  ; noise to make, 1 and up
_rainv: .res 1                  ; 0 to 15
_hum:   .res 1                  ; 1 = bell, 2 = cube
sclk:   .res 1
spos:   .res 2
hpos:   .res 1
hch:    .res 1
hclk:   .res 1
spt:    .res 1
sppos:  .res 2
fxn:    .res 1
fxf:    .res 1
seaph:  .res 2
b0s:    .res 9
        .segment "CODE"
; sinit: silence all three SIDs, set volumes, envelopes, pulse widths, filter, then the FM registers
sinit:  ldx #24
        lda #0
:       sta $d400,x
        sta $d420,x
        sta $d440,x
        dex
        bpl :-
        ; $d418 = $1f: volume 15, low pass filter
        lda #$1f
        sta $d418
        sta $d438
        sta $d458
        ; $d437 (res/filter of SID 2) = $f1: resonance 15, voice 1 (sea) through the filter
        lda #$f1                ; the sea runs through the filter
        sta $d437
        lda #$db
        sta $d425
        lda #$6c
        sta $d426
        lda #6
        sta $d421
        lda #$0c                ; rain
        sta $d42c
        lda #$24                ; rain noise pitch, SID 2 voice 2 frequency high byte
        sta $d428               ; was $d42f (voice 3) until 2026-12-25: the rain never clocked
        lda #$2a                ; voices: song, second voice, speech
        sta $d405
        sta $d445
        lda #$a9
        sta $d406
        lda #$89
        sta $d446
        lda #$3b
        sta $d40c
        sta $d44c
        lda #$48
        sta $d40d
        sta $d44d
        lda #$02
        sta $d413
        sta $d453
        lda #$67
        sta $d414
        sta $d454
        lda #$05
        sta $d443
        sta $d44a
        lda #$08
        sta $d403
        sta $d40a
        sta $d411
        lda #$04
        sta $d451
        ; send the (register, value) pairs of fmi to the FM chip until register 0; delays let the chip keep up
        ldx #0
:       lda fmi,x
        beq :+
        sta $df40
        lda fmi+1,x
        nop
        nop
        sta $df50
        ldy #8
@w:     dey
        bne @w
        inx
        inx
        bne :-
:       rts
; fmw: A = FM register, Y = value
fmw:    sta $df40               ; A = register, Y = value
        nop
        nop
        sty $df50
        rts
; FM setup: $01 waveform select on, then operator settings ($20 multiplier, $40 level, $60 attack/decay,
; $80 sustain/release, $c0 feedback) for the soft voices, and a second set for the bell on channel 3
; soft on channels 0 to 2, bell on 3
fmi:    .byte $01,$20,$bd,0,$08,0
        .byte $20,$61,$21,$61,$22,$61,$23,$61,$24,$61,$25,$61, $40,28,$41,28,$42,28,$43,19,$44,19,$45,19, $60,$42,$61,$42,$62,$42,$63,$32,$64,$32,$65,$32, $80,$25,$81,$25,$82,$25,$83,$15,$84,$15,$85,$15, $c0,8,$c1,8,$c2,8
        .byte $28,$07,$2b,$02, $48,20,$4b,10, $68,$f2,$6b,$f2, $88,$52,$8b,$82, $c3,4, 0

; once per frame. sclk divides by 9 for the song step (about 5.5 notes per second)
sound:  inc sclk
        lda sclk
        cmp #9
        bcs :+
        jmp @speech
:        lda #0
        sta sclk
        ldx #1
; SONGS: for Moss (X=1) then Clod (X=0). _sgo counts 16 down, the step number is 15 - _sgo,
; Moss uses the second half of _sbuf (ora #16)
@song:  lda _sgo,x
        beq @off
        dec _sgo,x
        lda #15
        sec
        sbc _sgo,x
        cpx #1
        bne :+
        ora #16
:       tay
        lda _sbuf,y
        beq @off
        tay
        cpx #1
        beq @m
        ; gate off then on again in the same frame restarts the envelope (waveforms: $10 triangle, $40 pulse)
        lda pl,y                ; Clod: round and low
        sta $d400
        lda ph,y
        sta $d401
        lda pl2,y
        sta $d407
        lda ph2,y
        sta $d408
        lda #$10
        sta $d404
        lda #$40
        sta $d40b
        lda #$11
        sta $d404
        lda #$41
        sta $d40b
        jmp @next
@m:     lda pl2,y               ; Moss: thin, an octave up
        sta $d440
        lda ph2,y
        sta $d441
        lda pl,y
        sta $d447
        lda ph,y
        sta $d448
        lda #$40
        sta $d444
        lda #$10
        sta $d44b
        lda #$41
        sta $d444
        lda #$11
        sta $d44b
        jmp @next
@off:   cpx #1
        beq :+
        lda #$10
        sta $d404
        lda #$40
        sta $d40b
        jmp @next
:       lda #$40
        sta $d444
        lda #$10
        sta $d44b
@next:  dex
        bmi @speech
        jmp @song
; SPEECH: every 4th frame one letter per creature. letter AND 31 = 1..26 indexes waveform and pitch.
@speech:
        inc spt
        lda spt
        cmp #4
        bcc @nature
        lda #0
        sta spt
        ldx #1
@word:  lda _spkn,x
        beq @quiet
        dec _spkn,x
        ldy sppos,x
        inc sppos,x
        cpx #1
        bne :+
        tya
        clc
        adc #9
        tay
:       lda _spk,y
        beq @quiet
        and #31
        tay
        lda lw,y
        cpx #1
        beq @ms
        sta $d412
        lda lf,y
        sta $d40f
        jmp @wn
; Moss speaks higher: freq * 1.5 (lsr, adc)
@ms:    sta $d452
        lda lf,y
        lsr a
        adc lf,y
        sta $d44f
        jmp @wn
; end of word (A is 0 here): rewind the letter position and close the gate
@quiet: sta sppos,x
        cpx #1
        beq :+
        lda #$40
        sta $d412
        bne @wn
:       lda #$40
        sta $d452
@wn:    dex
        bpl @word
; NATURE. Waves: 9 bit frame counter halved = 0..255 in 512 frames (10 s). 0..59: gate on and cutoff
; rises; after that gate off and cutoff falls slowly. So swell is fast, ebb is slow.
@nature:
        inc seaph               ; waves: 3 s up, 7 s down, the filter goes along
        bne :+
        inc seaph+1
:       lda seaph+1
        lsr a
        lda seaph
        ror a                   ; 0 to 255 in ten seconds
        cmp #60
        bcs :+
        asl a
        adc #10
        ldx #$81
        bne :++
:       sbc #60
        lsr a
        eor #$ff
        sec
        sbc #127
        ldx #$80
:       sta $d436
        stx $d424
        ; rain: sustain level of SID 2 voice 2 follows the rain strength 0..15, gate on only when raining
        lda _rainv
        asl a
        asl a
        asl a
        asl a
        ora #9
        sta $d42d
        lda _rainv
        beq :+
        lda #$81
        bne :++
:       lda #$80
:       sta $d42b
        ; new effect requested by C (_sfx): load envelope, pitch, waveform; gate off then on
        lda _sfx                ; short noises
        beq @run
        tax
        lda #0
        sta _sfx
        lda xw,x
        and #$fe
        sta $d432
        lda xa,x
        sta $d433
        lda xs,x
        sta $d434
        lda xf,x
        sta fxf
        sta $d42f
        lda xw,x
        sta $d432
        stx fxn
        jmp @bell
; running effect: add the frequency step, count down the length, then gate off
@run:   ldx fxn
        beq @bell
        lda fxf
        clc
        adc xd,x
        sta fxf
        sta $d42f
        dec xl_,x
        bne @bell
        lda xl0,x
        sta xl_,x
        lda xw,x
        and #$fe
        sta $d432
        lda #0
        sta fxn
; bell/cube: key off channel 3, set new pitch, key on
@bell:  lda _hum
        beq @land
        tax
        lda #0
        sta _hum
        lda #$b3
        ldy #0
        jsr fmw
        lda #$a3
        ldy bl_-1,x
        jsr fmw
        lda #$b3
        ldy bh_-1,x
        jsr fmw
; HUM: every 44 frames one step of the first (favourite) song of Clod (16 steps), then of Moss.
; The note goes to the next of three FM channels in turn, so tones overlap softly. Bit 5 of the
; $b0 register is key on: 'and #$df' releases a note.
@land:  inc hclk                ; the best song of one of them, very slow, on three soft voices
        lda hclk
        cmp #44
        bcc @done
        lda #0
        sta hclk
        ldy hpos
        inc hpos
        lda hpos
        and #31
        sta hpos
        tya
        cmp #16
        bcc :+
        adc #63                 ; Moss: 80 behind
:       tay
        lda _songs,y
        bne :+
        ldx hch                 ; a rest lets the last tone go
        lda b0s,x
        and #$df
        tay
        txa
        clc
        adc #$b0
        jmp fmw
:       tay
        ldx hch
        inx
        cpx #3
        bcc :+
        ldx #0
:       stx hch
        lda b0s,x
        and #$df
        sty i1
        tay
        txa
        clc
        adc #$b0
        jsr fmw
        ldy i1
        lda fl,y
        sta i2
        lda fh,y
        sta b0s,x
        txa
        clc
        adc #$a0
        ldy i2
        jsr fmw
        ldy b0s,x
        txa
        clc
        adc #$b0
        jsr fmw
@done:  rts
        .include "build/notes.inc"
