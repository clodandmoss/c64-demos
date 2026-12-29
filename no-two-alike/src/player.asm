; ============================================================================
; no-two-alike/player.asm : the music player. 18 tracks: 0-8 = the 9 voices of
; three SIDs ($d400, $d420, $d440), 9-17 = the 9 channels of an OPL FM chip
; (SFX Sound Expander / FM-YAM: address $df40, data $df50).
; Data comes from build/music.asm (written by score.py through lib2.py).
; Used by main.asm (p_init once, p_play once per frame) and by music.sh for
; the stand-alone .sid file.
;
; Time: 1 row = SPEED (11) frames = a sixteenth; 1 bar = ROWS (12) rows.
; Work is spread so no frame gets too heavy:
;   frame 0    step the 9 SID tracks
;   frame 1-3  step the FM tracks, three per frame (written at once)
;   frame 4    on the last row: look up the next bar's patterns
;   all frames 9 voice updates + 3 filter programs
; SID registers go to a shadow (sh) first and are copied to the chips at the
; start of the NEXT frame, so they are written at a fixed time.
;
; Pattern bytes (one bar of one track):
;   $00-$5f note, $7e key off, $7f hold, each followed by a length byte
;           (bits 0-6 rows, bit 7 = hard restart before the next note)
;   $80-$bf select instrument     $c0 legato (slide, no new attack)
;   $d0-$df velocity (FM only)
;
; Filter program step, 8 bytes: $d417 value, $d418 value, cutoff (0 = keep),
; cutoff slope lo/hi per frame, duration (255 = jump to step in byte 0).
; ============================================================================
; Frame-driven player: NSV SID voices on 3 SIDs, 9 FM voices (YM3526/YM3812 at $df40/$df50)
; Needs from the including file: NSID, NSV, NCH, SPEED, ROWS, music data

zp  = $fb                               ; zero page pointer (2 bytes)
tmp = $fd                               ; zero page scratch word

; p_init: silence, clear variables, position before the first row, preload.
p_init  jsr fminit
        ldx #0
        txa
-       sta vars,x                      ; two overlapping pages clear all of vars (256..512 bytes)
        sta varsend-256,x
        inx
        bne -
        ldx #NSID*25-1                  ; the 75 shadow registers
-       sta sh,x
        dex
        bpl -
        ldx #NCH-1
        lda #$fe                        ; gmask is ANDed into the waveform: $fe = gate forced off
-       sta gmask,x
        dex
        bpl -
        ldx #NSID-1
-       ldy sidoff,x
        lda #$0f
        sta sh+24,y                     ; volume 15 on each SID
        dex
        bpl -
        lda #SPEED-1                    ; so the first p_play starts a row ...
        sta frame
        lda #ROWS-1
        sta row
        lda #$ff                        ; ... and the bar counter wraps to 0
        sta bar
        ldx #NCH-1
        lda #1
-       sta dur,x                       ; duration 1: every track fetches on the first row
        dex
        bpl -
        jmp preload

; p_dump: shadow to chips. Unrolled, constant time (about 600 cycles).
; Order: volume, then per register number the same register of all 3 SIDs,
; list reversed: waveform/control registers (4, 11, 18) come last, after
; attack/decay and sustain/release are in place.
; Write shadow registers, waveform last per voice
p_dump
        lda sh+24
        sta $d418                       ; $d418 of SID 1, 2, 3
        lda sh+49
        sta $d438
        lda sh+74
        sta $d458
        .for v in [4,11,18,6,5,13,12,20,19,3,2,1,0,10,9,8,7,17,16,15,14,21,22,23][::-1]  ; SID offsets: freq 0/1, pulse 2/3, ctrl 4, AD 5, SR 6 (+7 per voice), filter 21-23
        lda sh+v
        sta $d400+v
        lda sh+25+v
        sta $d420+v
        lda sh+50+v
        sta $d440+v
        .next
        rts

; p_play: call once per frame.
p_play
        jsr p_dump                      ; first: last frame's registers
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
        tay                             ; which third of the FM tracks: tracks(X = first, Y = last-1)
        ldx fmhi_-1,y
        lda fmlo_-1,y
        tay
        jsr tracks
        jmp _nofm
_pre    bne _nofm                       ; (Z still from cmp #4: only frame 4 comes here)
        ldy row                         ; last row of the bar: prepare the next one
        cpy #ROWS-1
        bne _nofm
        jsr preload
_nofm   ldx #NSV-1                      ; effects of the 9 SID voices
-       jsr chan
        dex
        bpl -
        ldx #NSID-1                     ; filters of the 3 SIDs
-       jsr filt
        dex
        bpl -
        rts

; preload: for all 18 tracks fetch the pattern address of the next bar
; (nbar) from the order lists ordN.
; Track pointers of the next bar, done ahead in a quiet frame
preload ldy bar
        iny
        .if CITY                        ; (not used here, CITY = 0)
        cpy lastbar
        bcc +
        ldy loopbar
        .else
        cpy #NBARS
        bcc +
        ldy #LOOPBAR
        .endif
+       sty nbar                        ; bar*2 = offset in a .word list
        tya
        asl a
        sta tbar
        lda #0
        rol a
        sta tbar+1
        ldx #NCH-1
-       lda ordl,x                      ; pointer to the order list of track X
        clc
        adc tbar
        sta zp
        lda ordh,x
        adc tbar+1
        sta zp+1
        ldy #0
        lda (zp),y
        sta plo,x                       ; pattern start of track X
        iny
        lda (zp),y
        sta phi,x
        dex
        bpl -
        rts

fmhi_   .byte NSV+2,NSV+5,NSV+8         ; first track (+1 offset via index-1) of the three FM groups
fmlo_   .byte NSV-1,NSV+2,NSV+5         ; stop value of each group

; rowtick: next row. At a bar end take the preloaded patterns and start the
; filter programs that begin in this bar. Then step the 9 SID tracks.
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
-       lda fordl,x                     ; ford0..2: filter program per bar for each SID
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
; tracks: for X down to Y+1: count the duration down, fetch the next event
; when it reaches 0.
tracks  sty tlast
_t1     dec dur,x
        bne +
        jsr fetch
+       dex
        cpx tlast
        bne _t1
        rts

; fetch: read pattern bytes of track X until a note; the pointer (plo/phi)
; moves along. SID tracks go to sidnote, FM tracks to fmnote.
fetch   lda plo,x
        sta zp
        lda phi,x
        sta zp+1
        ldy #0
        sty leg                         ; legato flag off
_f0     lda (zp),y
        iny
        cmp #$80                        ; below $80: a note
        bcc _note
        cmp #$c0                        ; exactly $c0: legato
        beq _leg
        bcc +                           ; below $c0: instrument
        and #$0f                        ; else velocity
        sta vel,x
        jmp _f0
+
        and #$3f
        sta inst,x
        jmp _f0
_leg    sta leg
        jmp _f0
_note   sta tmp                         ; note number
        lda (zp),y
        iny
        sta hrf,x                       ; bit 7 = hard restart flag
        and #$7f
        sta dur,x
        tya
        clc
        adc plo,x                       ; advance the track pointer
        sta plo,x
        bcc +
        inc phi,x
+       cpx #NSV                        ; tracks 0-8 are SID voices
        bcc sidnote
        jmp fmnote
; sidnote(X = voice, tmp = note): start a note. Also used by the irq for the
; live ice voice.
sidnote                         ; X = voice, tmp = note, inst set, leg = 0
_sidn
        lda tmp
        cmp #$7f                        ; $7f: keep what plays
        beq _rts
        cmp #$7e
        bne +
        lda #$fe                        ; $7e: gate off (release)
        sta gmask,x
_rts    rts
+       sta note,x
        tay
        lda flo,y                       ; flo/fhi: SID frequency for PAL
        sta tglo,x
        lda fhi,y
        sta tghi,x
        lda leg                         ; legato: only the target changes, the glide does the rest
        bne _rts
        lda tglo,x                      ; new note: start at the target pitch
        sta balo,x
        lda tghi,x
        sta bahi,x
        lda #$ff
        sta gmask,x
        sta trig,x                      ; trigger mark (nothing in this file reads it)
        sta newn,x                      ; newn: first frame shows gate+test only
        lda #0
        sta vofl,x
        sta vofh,x
        sta vph,x
        ldy inst,x
        lda i_wt,y
        sta wtp,x                       ; start of this instrument's wavetable
        lda i_vd,y
        sta vdel,x                      ; vibrato delay in frames
        lda i_pw,y
        beq +                           ; pulse width high byte, 0 = leave the pulse as it is
        sta pwh,x
        lda #0
        sta pwl,x
        sta pwd,x
+       lda i_ad,y
        pha
        lda i_sr,y
        pha
        lda i_fl,y                      ; filter program number
        sta tmp
        ldy soff,x                      ; register offset of this voice in the shadow
        pla
        sta sh+6,y                      ; SR ($d406)
        pla
        sta sh+5,y                      ; AD ($d405)
        lda #$09                        ; gate + TEST: oscillator reset, the real waveform comes next frame
        sta sh+4,y
        lda tmp
        beq +
        stx tmp+1                       ; fstart takes X = SID number, keep the voice in tmp+1
        pha
        lda chsid,x
        tax
        pla
        jsr fstart
        ldx tmp+1
+       rts

; FM note: tmp = note, $7f hold, $7e key off. X = track
; fmnote(X = track 9..17, tmp = note): FM channel = X - NSV.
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
        cmp finst-NSV,x                 ; another instrument than the channel holds?
        beq _same
        sta finst-NSV,x
        jsr fmpatch                     ; yes: write the 9 patch registers
        ldx tmp+1
_same   ldy inst,x      ; carrier level = patch + velocity
        lda fp_vol,y                    ; carrier total level = patch value + velocity (0 = loudest)
        clc
        adc vel,x
        cmp #$40
        bcc +                           ; clip to 6 bits
        lda #$3f
+       ora fp_ksl,y                    ; add key scale level bits
        tay
        lda fmop-NSV,x
        clc
        adc #$43                        ; register $40 + carrier operator of this channel
        jsr fmw
        jsr _off                        ; key off first, so the envelope restarts
_pitch  ldy note,x
        lda fmlo,y
        pha
        lda fmhi,y                      ; byte for $b0: key on, octave block, f-number high
        sta fmb0-NSV,x
        pla
        tay
        txa
        clc
        adc #$a0-NSV                    ; register $a0 + channel: f-number low
        jsr fmw
        ldy fmb0-NSV,x
        jmp _w
_done   rts
_off
_key    lda fmb0-NSV,x                  ; key off: same $b0 value with bit 5 (key on) cleared
        and #$1f
        tay
_w      txa
        clc
        adc #$b0-NSV
; fmw: write one OPL register. The chip wants a short pause after the address
; (two nops) and a longer one after the data (the caller's code is enough).
fmw     sta $df40       ; A = register, Y = value, keeps X  ; $df40 = OPL address port
        nop
        nop
        sty $df50                       ; $df50 = OPL data port
        rts

; Write patch of instrument A to FM track X
; fmpatch(A = instrument, X = track): 10 bytes per patch in fp:
; modulator $20,$40,$60,$80,$e0; carrier $20,$60,$80,$e0; $c0 (feedback).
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
        ldy fp+9,x                      ; $c0 + channel: feedback / connection
        jsr fmw
        ldy #0
-       lda fpreg,y     ; 30 cycles per register, the chip needs 23
        clc
        adc zp+1
        sta $df40
        lda fp,x                        ; register = base + operator slot of this channel
        inx
        iny
        sta $df50
        cpy #9
        bne -
        rts
fpreg   .byte $20,$40,$60,$80,$e0,$23,$63,$83,$e3  ; register bases: modulator, then carrier (+3)
fmop    .byte 0,1,2,8,9,10,16,17,18     ; operator slot offsets of channels 0-8

; Silence and set up the FM chip
; fminit: allow waveform select, rhythm mode off, all channels silent.
fminit  lda #$01
        ldy #$20                        ; register 1 bit 5: waveform select enable
        jsr fmw
        ldx #0
-       lda fmini,x                     ; pairs register,value until a zero register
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
        lda fmop,x                      ; $80 + op: release rate 15 (dies at once)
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
fmini   .byte $08,0,$bd,0,0             ; $08 = 0 (no CSM), $bd = 0 (no rhythm)

; chan(X = SID voice): the per frame effects: hard restart, wavetable, glide,
; vibrato, pulse width. A released voice is left alone after 50 frames.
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
_go     lda hrf,x                       ; hard restart wanted by the running note?
        bpl _nohr
        lda dur,x                       ; yes, in its last row ...
        cmp #1
        bne _nohr
        lda frame                       ; ... two frames before the end
        cmp #SPEED-2
        bne _nohr
        lda #$fe                        ; gate off and ADSR 0, so the next attack is not delayed (ADSR bug)
        sta gmask,x
        ldy soff,x
        lda #0
        sta sh+5,y
        sta sh+6,y
_nohr   lda newn,x                      ; just triggered: leave ctrl at $09 for one frame
        beq _wave
        lda #0
        sta newn,x
        jmp pulse
_wave   ldy wtp,x                       ; wavetable position
        lda wtw,y
        cmp #$ff                        ; $ff = jump
        bne +
        lda wtn,y
        tay
        lda wtw,y
+       and gmask,x                     ; gate off if the voice is released
        sta tmp
        lda wtn,y
        sta tmp+1
        iny
        tya
        sta wtp,x
        ldy soff,x
        lda tmp
        sta sh+4,y
        lda tmp+1                       ; note column: 0 = the played pitch, $80+n = fixed note n, else +n semitones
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

; glide: move balo/bahi towards tglo/tghi by the instrument's step, clamp.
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
        bcs _down                       ; carry clear = base below target: go up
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
        bcc _snap                       ; went below zero: snap to target
        lda balo,x
        cmp tglo,x
        lda bahi,x
        sbc tghi,x
        bcs _vib
_snap   lda tglo,x
        sta balo,x
        lda tghi,x
        sta bahi,x

; vibrato: after vdel frames. Depth: (frequency high byte * i_vs) / 2 per
; frame, 8 frame triangle (up, up, down x4, up, up).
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
; output: base pitch + vibrato offset + detune (i_dt, only adds).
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

; pulse: pulse width moves up and down between $03xx and $0dxx (i_ps = step).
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
_pw     ldy soff,x                      ; $d402/3 shadow
        lda pwl,x
        sta sh+2,y
        lda pwh,x
        sta sh+3,y
        rts

; fstart(A = program, X = SID): position = A*8 in ft, 0 = no program.
; Start filter program A on SID X
fstart  asl a
        asl a
        asl a
        sta fpos,x
        lda #0
        sta fcnt,x
        rts

; filt(X = SID): run the filter program one frame.
filt    lda fpos,x
        beq _rts
        tay
        lda fcnt,x
        bne _run
        lda ft+5,y
        cmp #$ff                        ; duration 255 = jump
        bne +
        lda ft,y
        jsr fstart
        jmp filt
+       sta fcnt,x
        lda ft+2,y
        beq +
        sta fcut,x                      ; cutoff 0: go on from the current value
        lda #0
        sta fcul,x
+       lda ft,y
        pha                             ; ft+0 -> $d417 (resonance, which voices), ft+1 -> $d418 (mode, volume)
        lda ft+1,y
        ldy sidoff,x
        sta sh+24,y
        pla
        sta sh+23,y
        jmp _wr
; ramp: 16 bit cutoff (fcut:fcul) + slope each frame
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
        adc #8                          ; next 8 byte step
        sta fpos,x
_wr     lda fcut,x
        ldy sidoff,x
        sta sh+22,y                     ; $d416: cutoff high byte
_rts    rts

sidoff  .byte 0,25,50                   ; shadow offset of each SID
soff    .byte 0,7,14,25,32,39,50,57,64  ; shadow offset of each voice
chsid   .byte 0,0,0,1,1,1,2,2,2         ; SID of each voice

; Shadow registers on page offset 64, then all player variables (cleared by
; p_init). One byte per track unless noted.
        .align 256
        .fill 64
sh      .fill NSID*25
        .align 256
vars
frame   .byte 0                         ; frame in row, row in bar, bar in song
row     .byte 0
bar     .byte 0
leg     .byte 0                         ; legato flag of the event being read
tlast   .byte 0
nbar    .byte 0
tbar    .word 0
plo     .fill NCH                       ; track pointer into the pattern
phi     .fill NCH
dur     .fill NCH                       ; rows left
hrf     .fill NCH                       ; hard restart flag (bit 7)
inst    .fill NCH
note    .fill NCH
gmask   .fill NCH                       ; $ff or $fe, ANDed into the waveform
quiet   .fill NCH                       ; frames since release
newn    .fill NCH
trig    .fill NCH
wtp     .fill NCH
balo    .fill NCH                       ; base pitch ...
bahi    .fill NCH
tglo    .fill NCH                       ; ... and glide target
tghi    .fill NCH
vofl    .fill NCH                       ; vibrato offset
vofh    .fill NCH
vph     .fill NCH
vdel    .fill NCH
vel     .fill NCH
pwl     .fill NCH
pwh     .fill NCH
pwd     .fill NCH                       ; pulse direction
fpos    .fill NSID                      ; filter: position, frames left, cutoff fraction and value
fcnt    .fill NSID
fcul    .fill NSID
fcut    .fill NSID
varsend
        .cerror varsend-vars < 256 || varsend-vars > 512
finst   .fill 9                         ; patch loaded in each FM channel
fmb0    .fill 9                         ; last $b0 value of each FM channel
