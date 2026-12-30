;
; The player. Assembled into the program at $1000 and, via tune.asm, into plain-bob.sid.
; Two kinds of sound:
;   - the bells, computed live from the method: per SID, voice 1 = carrier with ring modulation,
;     voice 3 = modulator (silent, only its oscillator is used). The blows rotate over the SIDs.
;   - three score channels (floor, line, drums) from score.py, one per SID on voice 2.
; m_init: A = number of SIDs (1 or 3). m_play: once a frame.

; PLAIN BOB, music. The bells follow the method, computed live. The rest is a score
; m_init: A = number of SIDs, 1 or 3. m_play: once a frame
; Bell: carrier (2+t)/2, modulator (2-t)/2 times the note. The ring gives t and 2: third and octave of a church bell

; m_init: clear variables and SIDs, rounds in cur, open the three score streams, filter setup
m_init  sta nsid
        ldx #mvend-mv-1
        lda #0
-       sta mv,x
        dex
        bpl -
        ldx #$18
-       sta $d400,x
        ldy nsid
        dey
        beq +
        sta $d420,x
        sta $d440,x
+       dex
        bpl -
        ldx #5
-       txa
        sta cur,x
        dex
        bpl -
        ldx #2                          ; three score channels
-       lda strl,x              ; streams
        sta spl,x
        lda strh,x
        sta sph,x
        lda #1
        sta cdur,x
        ldy sidof,x
        lda nsid
        cmp #1
        bne +
        ldy #0
; $D417: resonance 15, voice 2 filtered. $D418: low pass, volume 15
+       lda #$f2
        sta $d417,y
        lda #$1f
        sta $d418,y
        lda #$40
        sta $d416,y
        dex
        bpl -
; SID 2 has its own filter setting. (The LDA #$02 is not stored anywhere.)
        lda #$02                ; drums past the filter
        ldy nsid
        dey
        beq +
        lda #$92
        sta $d437
        lda #$58
        sta $d436
+       lda #7
        sta mfr
        lda #5
        sta blow
        lda #$ff
        sta trow
        sta struck
        rts

; m_play: frame 6 of a blow: hard restart of the next bell voice. Frame 8: next blow.
; Every frame: the three score channels and the filter.
m_play  lda #$ff
        sta struck
        inc mfr
        lda mfr
        cmp #6
        bne +
        jsr damp
+       lda mfr
        cmp #8
        bcc +
        lda #0
        sta mfr
        jsr nblow
+       jsr bfade
        ldx #2
-       jsr chan
        dex
        bpl -
        jmp filt

; nblow: advance blow/row, choose the SID for this bell, count down the score notes, strike
; next blow
nblow   inc blow
        lda blow
        cmp #6
        bcc +
        lda #0
        sta blow
        inc trow
        jsr nrow
+       inc slot
        lda slot
        cmp nsid
        bcc +
        lda #0
        sta slot
+       ldx #2                  ; score channels count in blows
-       dec cdur,x
        bne +
        stx tx
        jsr fetch
        ldx tx
+       dex
        bpl -
        jsr which
        cmp #6
        bcs _no
        jmp strike
_no     rts

; which: which bell sounds on this blow (0..5, 5 = the tenor), $FF = none.
; rows 0-7 tolls before the start, rows 8-15 rounds that build up one bell at a time,
; then the order "cur", and from PRE+124 the last line as a solo.
; A = bell of this blow or $ff
which   lda trow
        cmp #8
        bcs +
        jsr mul6
        tay
        lda prel,y
        rts
+       cmp #PRE
        bcs +
        sbc #7                  ; carry clear: trow - 8, one more bell every row
        cmp blow
        bcc _ff
        bcs _cur
+       cmp #PRE+124
        bcs +
_cur    ldy blow
        lda cur,y
        rts
+       sbc #PRE+124
        jsr mul6
        tay
        lda solo,y
        rts
_ff     lda #$ff
        rts
; index = row * 6 + blow
mul6    sta tm
        asl a
        adc tm
        asl a
        adc blow
        rts

; nrow: apply the change that leads into row trow (the same method as the pictures)
; new row: apply the change that leads to it
nrow    lda trow
        cmp #PRE+1
        bcc nrx
        cmp #PRE+121
        bcs nrx
        sbc #PRE                ; changes 0 to 119
        jsr chgof
        sta chg
        tax
        ldy chga,x
        jsr swap
        ldx chg
        ldy chgb,x
        bmi nrx
swap    lda cur,y
        pha
        lda cur+1,y
        sta cur,y
        pla
        sta cur+1,y
nrx      rts
; chgof: change n -> kind. Changes alternate "5" (0) and "1" (1); every tenth is a lead end:
; plain (2), and every fourth of those a bob (3).
; A = number of the change, gives 0 (5ths) 1 (1st) 2 (plain lead end) 3 (bob)
chgof   ldx #$ff
        sec
-       inx
        sbc #10
        bcs -
        adc #10
        cmp #9
        bcc +
        txa
        and #3
        cmp #3
        lda #2
        adc #0
        rts
+       and #1
        rts
; the two swaps of each kind (left place of the pair, $FF = none)
chga    .byte 0,1,2,1
chgb    .byte 2,3,$ff,$ff

; damp: empty ADSR and gate off on the next bell's SID shortly before the strike, so the attack
; is on time (works around the SID's ADSR delay bug)
; two frames before a blow: empty the envelope of the next voice
damp    ldx slot
        inx
        cpx nsid
        bcc +
        ldx #0
+       ldy sidof,x
        lda blow                ; long bells ring on in the solo
        lda trow
        cmp #PRE+124
        bcs _x
        lda #0
        sta $d405,y
        sta $d406,y
        lda #$14
        sta $d404,y
_x      rts

; strike: bell A on SID number "slot": modulator frequency to voice 3, carrier to voice 1,
; attack/decay from "bad", then triangle + ring modulation + gate ($15). The ring modulator
; makes sum and difference of the two: 2x and 1.2x (or 1.25x) the bell's note.
strike  sta struck
        tax
        ldy slot
        lda sidof,y
        tay
        lda fml,x
        sta $d40e,y
        lda fmh,x
        sta $d40f,y
        lda #0
        sta $d412,y
        sta $d413,y
        sta $d414,y
        lda fcl,x
        sta $d400,y
        lda fch,x
        sta $d401,y
        lda bad,x
        sta $d405,y
        lda #$00
        sta $d406,y
        lda trow
        cmp #PRE+124
        bcc +
        lda #$0b
        sta $d405,y
        lda #$14
        sta $d404,y
+       lda #$15
        sta $d404,y
bfade   rts
bad     .byte $09,$09,$09,$09,$0a,$0a

; fetch: next event of score channel X. Stream bytes: $80+i = instrument i; note, duration (in
; blows); note $60 = rest, $61 = tie; $FF = end.
; next event of channel X
fetch   lda spl,x
        sta zp
        lda sph,x
        sta zp+1
        ldy #0
_n      lda (zp),y
        cmp #$ff
        beq _end
        iny
        cmp #$80
        bcc +
        and #$7f
        sta cins,x
        jmp _n
+       pha
        lda (zp),y
        iny
        sta cdur,x
        tya
        clc
        adc spl,x
        sta spl,x
        bcc +
        inc sph,x
+       pla
        cmp #$61
        beq _x
        bcs _x
        cmp #$60
        bne _note
        lda #0
        sta cgate,x
_x      rts
_end    lda #255
        sta cdur,x
        rts
_note   sta cnote,x
        ldy cins,x
        lda iwp,y
        sta cwp,x
        lda ipw,y
        sta cpwh,x
        lda #0
        sta cpwl,x
        sta cvt,x
        lda #$ff
        sta cgate,x
        lda ick,y
        beq +
        sta ckick
+       jsr chsid
        bcs _x
        lda iad,y
        pha
        lda isr,y
        ldy ty
        sta $d40d,y
        pla
        sta $d40c,y
        rts

; chsid: SID offset of channel X in ty; carry set = not audible. With one SID only one score
; channel plays: the floor up to row PRE+78, then the line. (The drum channel never plays then.)
; Y = instrument kept, ty = SID offset of channel X, carry set: channel is mute
chsid   lda nsid
        cmp #1
        beq +
        lda sidof,x
        sta ty
        clc
        rts
+       lda #0                  ; one SID: floor first, then the drums with it, then the tune
        sta ty
        lda trow
        cmp #PRE+79
        lda #0
        bcc +
        lda #1
+       sta tm
        cpx tm
        beq +
        sec
        rts
+       clc
        rts

; chan: per frame: gate off before the note ends, wave table, arpeggio/drum pitch, vibrato,
; pulse sweep, registers of voice 2
; one frame of channel X
chan    jsr chsid
        bcc +
        rts
+       ldy cins,x
        lda cdur,x              ; gate off before the end
        cmp #1
        bne +
        lda mfr
        clc
        adc iof,y
        cmp #8
        bcc +
        jsr nextis              ; not before a tie
        bcs +
        lda #0
        sta cgate,x
        lda mfr
        cmp #6
        bcc +
        lda iof,y
        cmp #5                  ; soft voices keep their release
        bcs +
        ldy ty
        lda #0                  ; empty envelope, so the next note starts on time
        sta $d40c,y
        sta $d40d,y
; wave table step; $FF = jump (target in warp)
+       ldy cwp,x
        lda wctl,y
        cmp #$ff
        bne +
        lda warp,y
        tay
        lda wctl,y
+       and #$fe
        sta tm
        lda wctl,y
        and #1
        and cgate,x
        ora tm
        sta tm                  ; control
; warp < $80: semitones above the note; >= $80: fixed pitch, high byte (drums)
        lda warp,y
        iny
        sty tw
        cmp #$80
        bcs _abs
        adc cnote,x
        tay
        lda ntl,y
        sta fl
        lda nth,y
        sta fh
; vibrato from frame 20: period 12 frames, 6 up, 6 down
        ldy cins,x              ; vibrato after a while
        lda ivb,y
        beq _put
        sta va
        lda cvt,x
        cmp #20
        bcs +
        inc cvt,x
        bne _put
+       inc cvt,x
        lda cvt,x
        cmp #32
        bcc +
        lda #20
        sta cvt,x
+       sec
        sbc #20
        cmp #6
        bcs _dn
        lda fl
        clc
        adc va
        sta fl
        bcc _put
        inc fh
        bne _put
_dn     lda fl
        sec
        sbc va
        sta fl
        bcs _put
        dec fh
        jmp _put
_abs    and #$7f
        sta fh
        lda #0
        sta fl
_put    lda tw
        sta cwp,x
; pulse width sweep
        ldy cins,x
        lda cpwl,x
        clc
        adc ips,y
        sta cpwl,x
        bcc +
        inc cpwh,x
        lda cpwh,x
        and #$0f
        sta cpwh,x
+       ldy ty
        lda fl
        sta $d407,y
        lda fh
        sta $d408,y
        lda cpwl,x
        sta $d409,y
        lda cpwh,x
        sta $d40a,y
        lda tm
        sta $d40b,y
; on the third SID: the kick goes through the filter with a falling cutoff, other drums around it
        cpx #2                  ; drums: the resonance follows the kick, the rest goes past the filter
        bne _q
        cpy #$40
        bne _q
        lda cins,x
        cmp #KICK
        bne +
        lda fh
        lsr a
        adc #1
        sta $d456
        lda #$f2
        bne _r
+       lda #$f0
_r      sta $d457
_q      rts
; nextis: is the next event a tie?
; carry set when the next event of X is a tie
nextis  lda spl,x
        sta zp
        lda sph,x
        sta zp+1
        sty tz
        ldy #0
        lda (zp),y
        ldy tz
        cmp #$61
        beq +
        clc
        rts
+       sec
        rts

; filt: cutoff of SID 1 = brightness curve (one value per bar) + kick accent that decays
filt    lda trow
        bpl +
        cmp #$ff
        bne +
        lda #0
+       lsr a
        tay
        lda cuttab,y
        clc
        adc ckick
        sta $d416
        lda ckick
        beq +
        lsr a
        lsr a
        lsr a
        sta tm
        lda ckick
        sec
        sbc tm
        sbc #1
        bcs _s
        lda #0
_s      sta ckick
+       rts

; SID offset per channel, start of the score streams
sidof   .byte 0,$20,$40
strl    .byte <bstr,<lstr,<dstr
strh    .byte >bstr,>lstr,>dstr
; ---- variables (mv..mvend are cleared by m_init) ----
mv
nsid0   .byte 0
mfr     .byte 0                 ; frame of the blow, 0 to 7
blow    .byte 0                 ; 0 to 5
trow    .byte 0                 ; row of the piece
struck  .byte 0                 ; bell struck in this frame or $ff
slot    .byte 0
chg     .byte 0
cur     .fill 6
ckick   .byte 0
spl     .fill 3
sph     .fill 3
cdur    .fill 3
cins    .fill 3
cnote   .fill 3
cgate   .fill 3
cwp     .fill 3
cpwl    .fill 3
cpwh    .fill 3
cvt     .fill 3
tm      .byte 0
tw      .byte 0
tx      .byte 0
ty      .byte 0
tz      .byte 0
va      .byte 0
fl      .byte 0
fh      .byte 0
mvend
nsid    .byte 0
        .include "build/score.inc"
