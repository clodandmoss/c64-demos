; NOTE: the music driver. Assembled at $1000 through build/tune.asm (music.sh).
; p_init once, p_play once per frame (main.asm calls it from irq2; the .sid file
; calls the same vectors).
; - SID output goes through a shadow copy (sh, 25 bytes per chip) that is written to
;   the chips at the START of the next call, so the write timing is fixed.
; - Work is spread over the 5 frames of a row: frame 0 = SID tracks, frames 1..3 =
;   three FM tracks each, frame 4 = prepare the next bar. Keeps each call short.
; - main.asm reads bar, row, frame and trig for the picture.
; Frame-driven player: NSV SID voices on 3 SIDs, 9 FM voices (YM3526/YM3812 at $df40/$df50)
; Needs from the including file: NSID, NSV, NCH, SPEED, ROWS, music data

zp  = $fb                       ; zero page pointer, 2 bytes ($fb/$fc)
tmp = $fd                       ; scratch, 2 bytes ($fd/$fe)

; Init: silence FM, clear all variables, volume 15 on each SID, position before bar 0.
p_init  jsr fminit
        ldx #0
        txa
-       sta vars,x              ; clears two overlapping pages: vars is between 256 and 512 bytes (see .cerror)
        sta varsend-256,x
        inx
        bne -
        ldx #NSID*25-1
-       sta sh,x
        dex
        bpl -
        ldx #NCH-1
        ; gmask is ANDed with every waveform byte: $fe forces the gate bit off.
        lda #$fe
-       sta gmask,x
        dex
        bpl -
        ldx #NSID-1
-       ldy sidoff,x
        lda #$0f
        sta sh+24,y
        dex
        bpl -
        ; Preset the counters so that the first p_play starts row 0 of bar 0.
        lda #SPEED-1
        sta frame
        lda #ROWS-1
        sta row
        lda #$ff
        sta bar
        ldx #NCH-1
        lda #1
-       sta dur,x
        dex
        bpl -
        jmp preload

; Copy the shadow registers to the three SIDs. $d418 (volume/filter mode) first.
; Write shadow registers, waveform last per voice
p_dump
        lda sh+24
        sta $d418
        lda sh+49
        sta $d438
        lda sh+74
        sta $d458
        ; Unrolled. The list is reversed ([::-1]), so per chip the order is: cutoff and
        ; resonance, then frequency and pulse width, then all AD/SR, then the three control
        ; registers last. ADSR is in place before the gate changes.
        .for v in [4,11,18,6,5,13,12,20,19,3,2,1,0,10,9,8,7,17,16,15,14,21,22,23][::-1]
        lda sh+v
        sta $d400+v
        lda sh+25+v
        ; second SID at $d420
        sta $d420+v
        lda sh+50+v
        ; third SID at $d440
        sta $d440+v
        .next
        rts

; Play, once per frame.
p_play
        jsr p_dump
        inc frame
        lda frame
        cmp #SPEED
        bcc _noti
        lda #0
        sta frame
        jsr rowtick
        jmp _nofm
; A = 1, 2 or 3: fmhi_[A-1] = first track, fmlo_[A-1] = stop value (exclusive).
_noti   cmp #4          ; FM tracks in three parts on frames 1 to 3
        bcs _pre
        tay
        ldx fmhi_-1,y
        lda fmlo_-1,y
        tay
        jsr tracks
        jmp _nofm
; Frame 4 of the last row: fetch the pattern pointers for the next bar.
_pre    bne _nofm
        ldy row
        cpy #ROWS-1
        bne _nofm
        jsr preload
; Every frame: envelope/wavetable/pitch for the SID voices, then the filters.
_nofm   ldx #NSV-1
-       jsr chan
        dex
        bpl -
        ldx #NSID-1
-       jsr filt
        dex
        bpl -
        rts

; Track pointers of the next bar, done ahead in a quiet frame
; nbar = bar + 1 (or LOOPBAR at the end). For each track: pattern pointer =
; word at ord<track> + 2 * nbar.
preload ldy bar
        iny
        cpy #NBARS
        bcc +
        ldy #LOOPBAR
+       sty nbar
        tya
        asl a
        sta tbar
        lda #0
        rol a
        sta tbar+1
        ldx #NCH-1
-       lda ordl,x
        clc
        adc tbar
        sta zp
        lda ordh,x
        adc tbar+1
        sta zp+1
        ldy #0
        lda (zp),y
        sta plo,x
        iny
        lda (zp),y
        sta phi,x
        dex
        bpl -
        rts

fmhi_   .byte NSV+2,NSV+5,NSV+8
fmlo_   .byte NSV-1,NSV+2,NSV+5

; New row. At a bar boundary take over nbar and start this bar's filter programs.
rowtick
        inc row
        lda row
        cmp #ROWS
        bcc _row
        lda #0
        sta row
        lda nbar
        sta bar
        ldx #NSID-1
-       lda fordl,x
        sta zp
        lda fordh,x
        sta zp+1
        ldy bar
        lda (zp),y
        beq +
        jsr fstart
+       dex
        bpl -
_row    ldx #NSV-1
        ldy #$ff

; Count down each track's event length; fetch the next event at zero.
; Step tracks X down to Y+1
tracks  sty tlast
_t1     dec dur,x
        bne +
        jsr fetch
+       dex
        cpx tlast
        bne _t1
        rts

; Read one event of track X. Prefix bytes: $80.. instrument, $c0 legato,
; $d0.. FM attenuation. Then note and length.
fetch   lda plo,x
        sta zp
        lda phi,x
        sta zp+1
        ldy #0
        sty leg
_f0     lda (zp),y
        iny
        cmp #$80
        bcc _note
        cmp #$c0
        beq _leg
        bcc +
        and #$0f
        sta vel,x
        jmp _f0
+
        and #$3f
        sta inst,x
        jmp _f0
_leg    sta leg
        jmp _f0
_note   sta tmp
        lda (zp),y
        iny
        sta hrf,x
        and #$7f                ; bit 7 of hrf = hard restart wanted before the next note
        sta dur,x
        tya
        clc
        adc plo,x
        sta plo,x
        bcc +
        inc phi,x
+       cpx #NSV                ; tracks 9..17 are FM
        bcc _sidn
        jmp fmnote
; SID voice. $7f = hold, $7e = release (gate off).
_sidn
        lda tmp
        cmp #$7f
        beq _rts
        cmp #$7e
        bne +
        lda #$fe
        sta gmask,x
_rts    rts
+       sta note,x
        tay
        lda flo,y
        sta tglo,x
        lda fhi,y
        sta tghi,x
        ; Legato: only the glide target changes, envelope and wavetable keep running.
        lda leg
        bne _rts
        ; New note: pitch at once, open the gate, reset vibrato and wavetable.
        lda tglo,x
        sta balo,x
        lda tghi,x
        sta bahi,x
        lda #$ff
        sta gmask,x
        sta trig,x              ; trig is read and cleared by main.asm: makes the window flash
        sta newn,x
        lda #0
        sta vofl,x
        sta vofh,x
        sta vph,x
        ldy inst,x
        lda i_wt,y
        sta wtp,x
        lda i_vd,y
        sta vdel,x
        lda i_pw,y              ; pulse width high byte; 0 in the instrument = keep the current pulse
        beq +
        sta pwh,x
        lda #0
        sta pwl,x
        sta pwd,x
+       lda i_ad,y
        pha
        lda i_sr,y
        pha
        lda i_fl,y
        sta tmp
        ldy soff,x
        pla
        sta sh+6,y
        pla
        sta sh+5,y
        lda #$09
        sta sh+4,y              ; $09 = test + gate for one frame: oscillator reset, so every attack sounds the same
        lda tmp
        beq +                   ; instrument has a filter program?
        ; X (track) is saved in tmp+1; fstart needs X = SID number.
        stx tmp+1
        pha
        lda chsid,x
        tax
        pla
        jsr fstart
        ldx tmp+1
+       rts

; FM note for track X (9..17). finst-NSV,x style indexing makes the FM arrays start at 0.
; FM note: tmp = note, $7f hold, $7e key off. X = track
fmnote  lda tmp
        cmp #$7f
        beq _done
        stx tmp+1
        cmp #$7e
        beq _off
        sta note,x
        lda leg
        bne _pitch
        sta newn,x
        lda #$ff
        sta trig,x
        lda inst,x
        cmp finst-NSV,x         ; patch already loaded in this channel?
        beq _same
        sta finst-NSV,x
        jsr fmpatch
        ldx tmp+1
_same   ldy inst,x      ; carrier level = patch + velocity  ; OPL level is attenuation: vel makes it quieter. Clamp to 6 bits.
        lda fp_vol,y
        clc
        adc vel,x
        cmp #$40
        bcc +
        lda #$3f
+       ora fp_ksl,y
        tay
        lda fmop-NSV,x          ; operator offset of this channel
        clc
        adc #$43                ; $40 + 3 (carrier) = $43: key scale level / total level
        jsr fmw
        jsr _off                ; key off before the new key on, so the envelope restarts
; Pitch: register $a0+ch = F-number low, $b0+ch = key on | block | F-number high.
_pitch  ldy note,x
        lda fmlo,y
        pha
        lda fmhi,y
        sta fmb0-NSV,x
        pla
        tay
        txa
        clc
        adc #$a0-NSV
        jsr fmw
        ldy fmb0-NSV,x
        jmp _w
_done   rts
; Key off: rewrite $b0+ch with bit 5 (key on) cleared, pitch unchanged.
_off
_key    lda fmb0-NSV,x
        and #$1f
        tay
_w      txa
        clc
        adc #$b0-NSV
; OPL write: register number to $df40, value to $df50 (Sound Expander / FM YAM).
fmw     sta $df40       ; A = register, Y = value, keeps X
        nop                     ; the chip needs a short wait between address and data
        nop
        sty $df50
        rts

; Write patch of instrument A to FM track X
; 10 register writes. Note: uses zp/zp+1 (the pattern pointer), free at this point.
fmpatch sta zp
        asl a
        asl a
        asl a
        clc
        adc zp
        adc zp          ; 10 bytes per patch
        sta zp
        lda fmop-NSV,x
        sta zp+1
        txa
        clc
        adc #$c0-NSV
        ldx zp
        ldy fp+9,x              ; byte 9 = $c0+channel: feedback / connection
        jsr fmw
        ldy #0
-       lda fpreg,y     ; 30 cycles per register, the chip needs 23
        ; $20,$40,$60,$80,$e0 for the modulator, $23,$63,$83,$e3 for the carrier,
        ; plus the channel's operator offset.
        clc
        adc zp+1
        sta $df40
        lda fp,x
        inx
        iny
        sta $df50
        cpy #9
        bne -
        rts
fpreg   .byte $20,$40,$60,$80,$e0,$23,$63,$83,$e3
fmop    .byte 0,1,2,8,9,10,16,17,18

; Silence and set up the FM chip
; Register $01 = $20: allow waveform select. $08 = 0, $bd = 0 (no rhythm mode).
fminit  lda #$01
        ldy #$20
        jsr fmw
        ldx #0
-       lda fmini,x
        beq _ch
        ldy fmini+1,x
        jsr fmw
        inx
        inx
        bne -
; All 9 channels: key off, carrier fully attenuated ($3f), fast release.
_ch     ldx #8
-       txa
        clc
        adc #$b0
        ldy #0
        jsr fmw
        lda fmop,x
        clc
        adc #$43
        ldy #$3f
        jsr fmw
        lda fmop,x
        clc
        adc #$83
        ldy #$0f
        jsr fmw
        lda #$ff
        sta finst,x
        lda #0
        sta fmb0,x
        dex
        bpl -
        rts
fmini   .byte $08,0,$bd,0,0

; Per frame work for SID voice X.
; Hard restart: 2 frames before the next note, gate off and AD = SR = 0, so the
; envelope generator is at a known state (avoids the SID ADSR delay bug).
chan    lda hrf,x
        bpl _nohr
        lda dur,x
        cmp #1
        bne _nohr
        lda frame
        cmp #SPEED-2
        bne _nohr
        lda #$fe
        sta gmask,x
        ldy soff,x
        lda #0
        sta sh+5,y
        sta sh+6,y
_nohr   lda newn,x              ; note started this frame: leave the test bit on, only update the pulse width
        beq _wave
        lda #0
        sta newn,x
        jmp pulse
; Wavetable step. $ff = jump to the index in wtn.
_wave   ldy wtp,x
        lda wtw,y
        cmp #$ff
        bne +
        lda wtn,y
        tay
        lda wtw,y
+       and gmask,x             ; note off clears the gate bit here
        sta tmp
        lda wtn,y
        sta tmp+1
        iny
        tya
        sta wtp,x
        ldy soff,x
        lda tmp
        sta sh+4,y
        lda tmp+1               ; note byte 0: the played note with glide and vibrato
        beq _base
        bpl _rel
        and #$7f                ; 128+n: absolute note n
        tay
        jmp _look
_rel    clc
        adc note,x              ; else: semitones above the played note
        tay
_look   lda flo,y
        sta tmp
        lda fhi,y
        ldy soff,x
        sta sh+1,y
        lda tmp
        sta sh,y
        jmp pulse

; balo/bahi = current base pitch, tglo/tghi = target. 16 bit compare and step
; by the glide speed, snap when passed.
_base   ; Glide base pitch to target
        ldy inst,x
        lda balo,x
        cmp tglo,x
        bne _gl
        lda bahi,x
        cmp tghi,x
        beq _vib
_gl     lda balo,x
        cmp tglo,x
        lda bahi,x
        sbc tghi,x
        bcs _down
        lda balo,x
        clc
        adc i_gl,y
        sta balo,x
        lda bahi,x
        adc i_gh,y
        sta bahi,x
        lda balo,x
        cmp tglo,x
        lda bahi,x
        sbc tghi,x
        bcc _vib
        bcs _snap
_down   lda balo,x
        sec
        sbc i_gl,y
        sta balo,x
        lda bahi,x
        sbc i_gh,y
        sta bahi,x
        bcc _snap
        lda balo,x
        cmp tglo,x
        lda bahi,x
        sbc tghi,x
        bcs _vib
_snap   lda tglo,x
        sta balo,x
        lda tghi,x
        sta bahi,x

_vib    lda vdel,x
        beq _dovib
        dec vdel,x
        jmp _out
_dovib  lda i_vs,y
        beq _out
        ; Depth = how many times bahi is added, then halved: vibrato width follows pitch.
        ; Step = pitch high byte scaled by depth
        lda bahi,x
        sta tmp
        lda i_vs,y
        tay
        lda #0
-       clc
        adc tmp
        dey
        bne -
        lsr a
        sta tmp
        inc vph,x               ; 8 step triangle: phases 2..5 go down, the rest up
        lda vph,x
        and #$07
        sta tmp+1
        cmp #2
        bcc _up
        cmp #6
        bcs _up
        lda vofl,x
        sec
        sbc tmp
        sta vofl,x
        bcs _out
        dec vofh,x
        jmp _out
_up     lda vofl,x
        clc
        adc tmp
        sta vofl,x
        bcc _out
        inc vofh,x
; Output = base + vibrato offset + detune (low byte, carry into high).
_out    lda balo,x
        clc
        adc vofl,x
        sta tmp
        lda bahi,x
        adc vofh,x
        sta tmp+1
        ldy inst,x
        lda i_dt,y
        clc
        adc tmp
        ldy soff,x
        sta sh,y
        lda tmp+1
        adc #0
        sta sh+1,y

; Pulse width sweep between $03xx and $0dxx, direction in pwd.
pulse   ldy inst,x
        lda i_ps,y
        beq _pw
        sta tmp
        lda pwd,x
        bne _pdn
        lda pwl,x
        clc
        adc tmp
        sta pwl,x
        bcc _pw
        inc pwh,x
        lda pwh,x
        cmp #$0d
        bcc _pw
        inc pwd,x
        bne _pw
_pdn    lda pwl,x
        sec
        sbc tmp
        sta pwl,x
        bcs _pw
        dec pwh,x
        lda pwh,x
        cmp #$03
        bcs _pw
        lda #0
        sta pwd,x
_pw     ldy soff,x
        lda pwl,x
        sta sh+2,y
        lda pwh,x
        sta sh+3,y
        rts

; Filter program A on SID X. Each step is 8 bytes; position 0 = none.
; Start filter program A on SID X
fstart  asl a
        asl a
        asl a
        sta fpos,x
        lda #0
        sta fcnt,x
        rts

; Per frame filter work for SID X. First frame of a step: load resonance/routing
; ($d417), mode/volume ($d418), optional new cutoff. Next frames: add the step.
filt    lda fpos,x
        beq _rts
        tay
        lda fcnt,x
        bne _run
        lda ft+5,y
        cmp #$ff                ; frames = 255: jump entry
        bne +
        lda ft,y
        jsr fstart
        jmp filt
+       sta fcnt,x
        lda ft+2,y
        beq +                   ; cutoff 0 = keep the current value
        sta fcut,x
        lda #0
        sta fcul,x
+       lda ft,y
        pha
        lda ft+1,y
        ldy sidoff,x
        sta sh+24,y
        pla
        sta sh+23,y
        jmp _wr
_run    lda fcul,x
        clc
        adc ft+3,y
        sta fcul,x
        lda fcut,x
        adc ft+4,y
        sta fcut,x
        dec fcnt,x
        bne _wr
        tya
        clc
        adc #8
        sta fpos,x
_wr     lda fcut,x
        ldy sidoff,x
        sta sh+22,y             ; shadow of $d416 (cutoff high)
_rts    rts

sidoff  .byte 0,25,50           ; start of each SID's block in sh
soff    .byte 0,7,14,25,32,39,50,57,64  ; shadow offset of each voice (0,7,14 per chip)
chsid   .byte 0,0,0,1,1,1,2,2,2  ; SID number of each voice

vars
frame   .byte 0
row     .byte 0
bar     .byte 0
leg     .byte 0
tlast   .byte 0
nbar    .byte 0
tbar    .word 0
plo     .fill NCH               ; pattern pointer per track
phi     .fill NCH
dur     .fill NCH               ; rows left of the current event
hrf     .fill NCH
inst    .fill NCH
note    .fill NCH
gmask   .fill NCH
newn    .fill NCH
trig    .fill NCH
wtp     .fill NCH
balo    .fill NCH               ; base pitch and glide target
bahi    .fill NCH
tglo    .fill NCH
tghi    .fill NCH
vofl    .fill NCH               ; vibrato offset and phase
vofh    .fill NCH
vph     .fill NCH
vdel    .fill NCH
vel     .fill NCH               ; FM attenuation
pwl     .fill NCH               ; pulse width and sweep direction
pwh     .fill NCH
pwd     .fill NCH
fpos    .fill NSID              ; filter position, frames left, cutoff (16 bit)
fcnt    .fill NSID
fcul    .fill NSID
fcut    .fill NSID
varsend
        .cerror varsend-vars < 256 || varsend-vars > 512  ; p_init relies on this size
sh      .fill NSID*25           ; shadow registers
finst   .fill 9                 ; patch loaded per FM channel
fmb0    .fill 9                 ; last $b0 value per FM channel
