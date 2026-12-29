; NOTE: the Night Shift player with three changes for this piece:
;   1. CITY = 1: the song can loop inside a range (lastbar / loopbar).
;   2. A voice that was released more than 50 frames ago is skipped (saves cycles).
;   3. sh (shadow registers) sits at a fixed offset in its own page, so the flight
;      path (plan.py) can fly over it.
; Called: p_init once, p_play once per frame. SID writes come from a shadow copy
; written at the start of each call. Frame 0 of a row = SID tracks, frames 1..3 =
; FM tracks, later frames: prepare the next bar.
; Frame-driven player: NSV SID voices on 3 SIDs, 9 FM voices (YM3526/YM3812 at $df40/$df50)
; Needs from the including file: NSID, NSV, NCH, SPEED, ROWS, music data

zp  = $fb                       ; zero page pointer
tmp = $fd                       ; scratch

; Init: FM setup, clear variables, volume 15, position before bar 0.
p_init  jsr fminit
        ldx #0
        txa
-       sta vars,x
        sta varsend-256,x
        inx
        bne -
        ldx #NSID*25-1
-       sta sh,x
        dex
        bpl -
        ldx #NCH-1
        lda #$fe                ; gmask: ANDed with every waveform byte, $fe = gate off
-       sta gmask,x
        dex
        bpl -
        ldx #NSID-1
-       ldy sidoff,x
        lda #$0f
        sta sh+24,y
        dex
        bpl -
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

; Copy the shadow registers to the SIDs at $d400, $d420, $d440. Reversed list: per
; chip the control (gate) registers are written last, after AD/SR.
; Write shadow registers, waveform last per voice
p_dump
        lda sh+24
        sta $d418
        lda sh+49
        sta $d438
        lda sh+74
        sta $d458
        .for v in [4,11,18,6,5,13,12,20,19,3,2,1,0,10,9,8,7,17,16,15,14,21,22,23][::-1]
        lda sh+v
        sta $d400+v
        lda sh+25+v
        sta $d420+v
        lda sh+50+v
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
_noti   cmp #4          ; FM tracks in three parts on frames 1 to 3
        bcs _pre
        tay
        ldx fmhi_-1,y
        lda fmlo_-1,y
        tay
        jsr tracks
        jmp _nofm
_pre    bne _nofm
        ldy row
        cpy #ROWS-1
        bne _nofm
        jsr preload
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
; nbar = bar + 1. CITY: at lastbar go to loopbar (free flight loops the song,
; at the end of the tour it stops on the last bar).
preload ldy bar
        iny
        .if CITY
        cpy lastbar
        bcc +
        ldy loopbar
        .else
        cpy #NBARS
        bcc +
        ldy #LOOPBAR
        .endif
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

; New row; at a bar boundary switch to nbar and start its filter programs.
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

; Step tracks X down to Y+1
; Count down event lengths, fetch the next event at zero.
tracks  sty tlast
_t1     dec dur,x
        bne +
        jsr fetch
+       dex
        cpx tlast
        bne _t1
        rts

; One event: prefixes $80 instrument, $c0 legato, $d0 FM attenuation, then note
; ($7f hold, $7e off) and length (bit 7 = hard restart before the next one).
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
        and #$7f
        sta dur,x
        tya
        clc
        adc plo,x
        sta plo,x
        bcc +
        inc phi,x
+       cpx #NSV
        bcc _sidn
        jmp fmnote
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
        lda leg
        bne _rts
        lda tglo,x
        sta balo,x
        lda tghi,x
        sta bahi,x
        lda #$ff
        sta gmask,x
        sta trig,x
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
        lda i_pw,y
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
        sta sh+4,y
        lda tmp
        beq +
        stx tmp+1
        pha
        lda chsid,x
        tax
        pla
        jsr fstart
        ldx tmp+1
+       rts

; FM note: tmp = note, $7f hold, $7e key off. X = track
; FM note for track X (9..17).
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
        cmp finst-NSV,x
        beq _same
        sta finst-NSV,x
        jsr fmpatch
        ldx tmp+1
_same   ldy inst,x      ; carrier level = patch + velocity
        lda fp_vol,y
        clc
        adc vel,x
        cmp #$40
        bcc +
        lda #$3f
+       ora fp_ksl,y
        tay
        lda fmop-NSV,x
        clc
        adc #$43
        jsr fmw
        jsr _off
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
_off
_key    lda fmb0-NSV,x
        and #$1f
        tay
_w      txa
        clc
        adc #$b0-NSV
; OPL: register number to $df40, value to $df50.
fmw     sta $df40       ; A = register, Y = value, keeps X
        nop
        nop
        sty $df50
        rts

; Write patch of instrument A to FM track X
; Load patch A into FM channel of track X.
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
        ldy fp+9,x
        jsr fmw
        ldy #0
-       lda fpreg,y     ; 30 cycles per register, the chip needs 23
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
; Set up the OPL chip and silence all 9 channels.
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

; NEW against Night Shift: gmask = $fe means released. After 50 frames the voice
; is skipped completely (release is over, nothing to update).
chan    lda gmask,x     ; a voice that is silent for a second costs nothing
        cmp #$ff
        beq _on
        lda quiet,x
        cmp #50
        bcs _zz
        inc quiet,x
        bcc _go
_zz     rts
_on     lda #0
        sta quiet,x
; Per frame work of a sounding SID voice: hard restart, wavetable, pitch.
_go     lda hrf,x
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
_nohr   lda newn,x
        beq _wave
        lda #0
        sta newn,x
        jmp pulse
_wave   ldy wtp,x
        lda wtw,y
        cmp #$ff
        bne +
        lda wtn,y
        tay
        lda wtw,y
+       and gmask,x
        sta tmp
        lda wtn,y
        sta tmp+1
        iny
        tya
        sta wtp,x
        ldy soff,x
        lda tmp
        sta sh+4,y
        lda tmp+1
        beq _base
        bpl _rel
        and #$7f
        tay
        jmp _look
_rel    clc
        adc note,x
        tay
_look   lda flo,y
        sta tmp
        lda fhi,y
        ldy soff,x
        sta sh+1,y
        lda tmp
        sta sh,y
        jmp pulse

; glide base pitch towards the target note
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

; vibrato after its delay
_vib    lda vdel,x
        beq _dovib
        dec vdel,x
        jmp _out
_dovib  lda i_vs,y
        beq _out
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
        inc vph,x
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

; pulse width sweep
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

; Start filter program A on SID X
; start filter program A on SID X
fstart  asl a
        asl a
        asl a
        sta fpos,x
        lda #0
        sta fcnt,x
        rts

; filter program step / sweep
filt    lda fpos,x
        beq _rts
        tay
        lda fcnt,x
        bne _run
        lda ft+5,y
        cmp #$ff
        bne +
        lda ft,y
        jsr fstart
        jmp filt
+       sta fcnt,x
        lda ft+2,y
        beq +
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
        sta sh+22,y
_rts    rts

sidoff  .byte 0,25,50
soff    .byte 0,7,14,25,32,39,50,57,64
chsid   .byte 0,0,0,1,1,1,2,2,2

        ; sh starts 64 bytes into its own page: plan.py reads its address and flies there.
        .align 256
        .fill 64
sh      .fill NSID*25
        .align 256
; Variables, cleared by p_init (between 256 and 512 bytes).
vars
frame   .byte 0
row     .byte 0
bar     .byte 0
leg     .byte 0
tlast   .byte 0
nbar    .byte 0
tbar    .word 0
plo     .fill NCH
phi     .fill NCH
dur     .fill NCH
hrf     .fill NCH
inst    .fill NCH
note    .fill NCH
gmask   .fill NCH
quiet   .fill NCH               ; frames since the note was released
newn    .fill NCH
trig    .fill NCH
wtp     .fill NCH
balo    .fill NCH
bahi    .fill NCH
tglo    .fill NCH
tghi    .fill NCH
vofl    .fill NCH
vofh    .fill NCH
vph     .fill NCH
vdel    .fill NCH
vel     .fill NCH
pwl     .fill NCH
pwh     .fill NCH
pwd     .fill NCH
fpos    .fill NSID
fcnt    .fill NSID
fcul    .fill NSID
fcut    .fill NSID
varsend
        .cerror varsend-vars < 256 || varsend-vars > 512
finst   .fill 9
fmb0    .fill 9
