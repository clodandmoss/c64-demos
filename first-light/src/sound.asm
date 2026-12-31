; sound.asm - the sound of First Light: three SIDs and an FM chip (OPL at
; $df40/$df50). Included by main.asm (PRG) and tune.asm (.sid file).
; Entry: s_init once, s_play once per PAL frame.
;
; The idea (Shepard-Risset rise): 8 pulse voices are spread over a 4 octave
; "ladder" in fifths and octaves and all move up together. A voice that leaves
; the top comes back at the bottom. Its loudness is set by its pulse width
; (thin = quiet) and is zero at both ends, so the jump is not heard. The result
; seems to rise for two minutes and stays in place. The envelopes are opened once
; and never move.
;
; On top: FM bells on random ladder voices, two "birds" (SID voice and FM echo),
; then a pad that completes the chord and a short bell tune.
;
; SID map: $d400, $d420, $d440. $d42e-$d434 (SID 2 voice 3) is the bird, all
; other voices are ladder voices.

; FIRST LIGHT, the sound. Eight voices in fifths climb for two minutes and stay where they are:
; who leaves at the top comes in at the bottom, and both ends are silent.
; The envelopes never move. A pulse voice gets its loudness from its width.
; s_init: clear the zero page variables and all SID registers.
s_init  sei
        ldx #0
        txa
-       sta z,x
        inx
        cpx #zend-z
        bne -
        ldx #24
-       sta $d400,x
        sta $d420,x
        sta $d440,x
        dex
        bpl -
; The 8 ladder voices: AD = $f0 (8 s attack), SR = sustain/release per voice,
; control $41 (pulse + gate). They stay like this until the fade out.
        ldx #7
-       ldy sidof,x             ; all gates open, attack of eight seconds
        lda #$f0
        sta $d405,y
        lda level,x
        sta $d406,y
        lda #$41
        sta $d404,y
        dex
        bpl -
        lda #$33                        ; $d417: resonance 3, voices 1 and 2 through the filter
        sta $d417
        sta $d437
        lda #$37                        ; third SID: all three voices filtered
        sta $d457
        lda #$1f
        sta $d418                       ; $d418: low pass, volume 15
        sta $d438
        sta $d458
        lda #$5d                        ; seed of the random generator
        sta seed
        lda #200                        ; first bird after at least 200 frames
        sta bwait
        sta bsil                        ; bell channels silent until first struck
        sta bsil+1
        sta bsil+2
        lda #120
        sta fmwait
        ldx #0                  ; FM: nine channels with one patch
        lda #$01
        ldy #$20                        ; FM register $01 = $20: allow wave form selection
        jsr fmw
        lda #$bd
        ldy #0                          ; FM register $bd = 0: no rhythm mode
        jsr fmw
; Set up the nine FM channels with their patches.
        ldx #8
-       stx tmp
        jsr patch
        ldx tmp
        dex
        bpl -
        rts
sidof   .byte $00,$20,$40,$07,$27,$47,$0e,$4e   ; the third voice of the second chip is a bird  ; register offset of each ladder voice: $d400+x
level   .byte $ab,$ab,$cb,$ab,$ab,$cb,$ab,$cb  ; SR values

; fmw: write Y into FM register A. The OPL needs time between the address and
; the data write and after it, hence the nops and pha/pla pairs.
; ---- FM ----
fmw     sta $df40               ; register A, value Y  ; address port
        nop
        nop
        sty $df50                       ; data port
        pha                     ; the chip needs a moment
        pla
        pha
        pla
        rts
; patch: channel X gets patch kind[X]. 10 operator registers (modulator and
; carrier), then $c0+ch (feedback/connection), then $b0+ch = 0 (key off).
patch   lda fop,x               ; bell for channels 0 to 2, pad for 3 to 7, bird for 8
        sta tmp+1
        lda kind,x
        tay
        ldx #0
-       lda preg,x
        clc
        adc tmp+1
        sta tmp+2
        sty tmp+3
        lda pats,y
        tay
        lda tmp+2
        jsr fmw
        ldy tmp+3
        iny
        inx
        cpx #10
        bne -
        lda pats,y
        tay
        lda tmp
        clc
        adc #$c0
        jsr fmw
        ldy #0
        lda tmp
        clc
        adc #$b0
        jmp fmw
fop     .byte 0,1,2,8,9,10,16,17,18     ; operator offset of channels 0-8
kind    .byte 0,0,0,11,11,11,11,11,22   ; patch offset in "pats": bell, pad, bird
preg    .byte $20,$40,$60,$80,$e0,$23,$43,$63,$83,$e3  ; operator registers, modulator then carrier
; Patches: 5 modulator bytes, 5 carrier bytes, 1 channel byte.
pats    .byte $04,$1e,$f3,$33,0, $01,$06,$f2,$24,0, 0   ; bell
        .byte $21,$22,$21,$25,0, $21,$0c,$21,$25,0, 4   ; pad, comes slowly
        .byte $01,$3f,$f0,$0f,0, $21,$10,$a3,$f8,0, 1   ; bird

; s_play: one frame. t counts frames. Before RISE (6144) the ladder climbs,
; after it "stand".
; ---- once a picture ----
s_play  inc t
        bne +
        inc t+1
+       lda t+1
        cmp #>RISE
        bcc climb
        jmp stand
; "rise" is the 24 bit position on the ladder: rise+2:rise+1 = step 0..1535
; (48 half tones x 32 steps), rise = fraction. Every frame add speed[t/16].
climb   lda t                   ; the speed changes every sixteen pictures
        sta tmp
        lda t+1
        ldx #4
-       lsr a
        ror tmp
        dex
        bne -
        tax
        lda #<speed
        clc
        adc tmp
        sta p
        txa
        adc #>speed
        sta p+1
        ldy #0
        lda rise
        clc
        adc (p),y
        sta rise
        bcc ladder
        inc rise+1
        bne ladder
        inc rise+2                      ; high byte of the step
        lda rise+2
        cmp #6                  ; four octaves are the whole ladder  ; 6 * 256 = 1536 steps: wrap
        bne ladder
        sty rise+2
; For each voice: position = (rise + offset) mod 1536. Six tables of 1536 bytes
; follow each other (freq lo, freq hi, pulse lo, pulse hi, FM fnum, FM block),
; so the next table is just 6 pages further.
ladder  ldx #7
-       lda rise+1              ; where on the ladder is voice X
        clc
        adc offl,x
        sta q
        lda rise+2
        adc offh,x
        cmp #6
        bcc +
        sbc #6
+       sta q+1
        sta where+8,x                   ; remember the position for the bells
        lda q
        sta where,x
        ldy sidof,x
        sty tmp
        clc
        lda q+1
        adc #>tabs
        sta p+1
        lda #<tabs
        sta p
        ldy q
        lda (p),y
        ldy tmp
        sta $d400,y                     ; frequency low
        lda p+1
        clc
        adc #6
        sta p+1
        ldy q
        lda (p),y
        ldy tmp
        sta $d401,y                     ; frequency high
        lda p+1
        clc
        adc #6
        sta p+1
        ldy q
        lda (p),y
        ldy tmp
        sta $d402,y                     ; pulse width low
        lda p+1
        clc
        adc #6
        sta p+1
        ldy q
        lda (p),y
        ldy tmp
        sta $d403,y                     ; pulse width high = the loudness
        dex
        bpl -
; Every 64 frames open the filters a little ($d416 = cutoff high).
        lda t                   ; the light comes into the sound too
        and #63
        bne +
        inc cut
+       lda cut
        clc
        adc #18
        sta $d416
        sta $d436
        adc #14
        sta $d456
; Bells: a countdown, shorter as time goes on. Then take one of the FM channels
; 0-2 in turn and tie it to a random ladder voice.
        dec fmwait              ; a bell on one of the voices, and it climbs with it
        bne +
        lda t+1
        asl a
        asl a
        eor #$ff
        sec
        sbc #110                ; 145 pictures at first, 53 at last  ; reload = 145 - 4 * (t high byte)
        sta fmwait
        jsr rnd
        ldy bell
        iny
        cpy #3
        bcc _n
        ldy #0
_n      sty bell
        and #7
        sta bvoice,y
        lda #0
        sta bsil,y
        lda #1
        sta bnew,y
; Update the three bells so they climb with their voices.
+       ldx #2
-       stx tmp+4
        jsr ring
        ldx tmp+4
        dex
        bpl -
        jmp birds
; ring: FM channel X follows ladder voice bvoice[x].
; In the top third go down two octaves (768 steps). Write only changed values.
ring    ldy bvoice,x
        lda where,y
        sta q
        lda where+8,y
        sta q+1
        cmp #4                  ; top third of the ladder: too high for a bell
        bcc +
        sbc #3
        sta q+1
        lda q+1
+       clc
        adc #>tabs+24*256               ; ">tabs+24*256" = page of table 4 (FM fnum low)
        sta p+1
        lda #<tabs
        sta p
        ldy q
        lda (p),y
        cmp lasta,x             ; the FM engine only wants to hear what is new
        beq _hi
        sta lasta,x
        tay
        txa
        clc                             ; $a0+ch: fnum low
        adc #$a0
        jsr fmw
_hi     lda p+1
        clc
        adc #6
        sta p+1
        lda bnew,x
        beq +
        ldy #0
        sty lastb,x
        txa
        clc
        adc #$b0                        ; $b0+ch: key off before a new strike
        jsr fmw
        lda #0
        sta bnew,x
+       lda bsil,x              ; not struck yet: no key
        bne _no
        ldy q
        lda (p),y
        cmp lastb,x
        beq _no
        sta lastb,x
        tay
        txa
        clc
        adc #$b0                        ; $b0+ch: key on, block, fnum high
        jmp fmw
_no     rts
offl    .byte <0,<224,<384,<608,<768,<992,<1152,<1376  ; ladder offsets of the voices: 0, 7, 12, 19, 24, 31, 36, 43 half tones
offh    .byte >0,>224,>384,>608,>768,>992,>1152,>1376

; stand: the rise has ended, the voices stay. tmp = frames since then.
; First 256 frames: every 32 frames add one FM pad note (channels 3-7).
; ---- it has arrived: the third, the seventh and the ninth come in, and a bell says two notes from the first tune of the night ----
stand   lda t
        sec
        sbc #<RISE
        sta tmp
        lda t+1
        sbc #>RISE
        sta tmp+1
        bne +
        lda tmp
        and #31
        bne _nopad
        lda tmp
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        cmp #5
        bcs _nopad
        tax
        ldy padl,x
        txa
        clc
        adc #$a3                        ; $a0+ch for channels 3-7
        jsr fmw
        ldy padh,x
        txa
        clc
        adc #$b3                        ; $b0+ch: key on
        jsr fmw
_nopad
; Open the filters further, up to 116.
+       lda t
        and #7
        bne +
        lda cut
        cmp #116
        bcs +
        inc cut
        lda cut
        adc #18
        sta $d416
        sta $d436
        sta $d456
; The bell tune: one step per 16 frames, index into "tune"; 0 = no note,
; 1-7 = note from tunel/tuneh. Channels 0-2 in turn: key off, fnum, key on.
+       lda tmp+1               ; the tune: one step is sixteen pictures
        cmp #>FADE
        bcs _fade
        lda tmp
        and #15
        bne _nt
        lda tmp
        lsr a
        lsr a
        lsr a
        lsr a
        sta tmp+2
        lda tmp+1
        asl a
        asl a
        asl a
        asl a
        ora tmp+2
        cmp #ntune
        bcs _nt
        tay
        lda tune,y
        beq _nt
        tax
        ldy bell
        iny
        cpy #3
        bcc _b
        ldy #0
_b      sty bell
        sty tmp+2
        txa
        pha
        ldy #0
        lda tmp+2
        clc
        adc #$b0
        jsr fmw
        pla
        tax
        ldy tunel-1,x
        lda tmp+2
        clc
        adc #$a0
        jsr fmw
        ldy tuneh-1,x
        lda tmp+2
        clc
        adc #$b0
        jsr fmw
_nt     jmp birds
; Fade out (from FADE = 1280 frames after RISE): one SID voice released every
; 16 frames, then the five pad notes. 512 frames later set "over".
_fade   bne _late
        lda tmp                 ; let go, one voice after the other
        and #15
        bne _nt
        lda tmp
        lsr a
        lsr a
        lsr a
        lsr a
        cmp #8
        bcs +
        tax
        ldy sidof,x
        lda level,x
        and #$f0
        ora #$0c
        sta $d406,y                     ; release $c, sustain kept
        lda #$40
        sta $d404,y                     ; pulse, gate off
        jmp birds
+       sbc #8
        cmp #5
        bcs _nt
        tax
        lda padh,x
        and #$1f                        ; clear the key on bit
        tay
        txa
        adc #$b3
        jsr fmw
        jmp birds
_late   cmp #>FADE+$200
        bcc _nt
        lda #1                  ; the night begins again
        sta over                        ; main.asm and tune.asm restart everything
        rts

; birds. The left bird is SID 2 voice 3: a chirp is a frequency sweep on a
; triangle wave. 8 "words" (tsee, trill, ...) in the tables below; a word is
; repeated wtimes. The right bird is FM channel 8 and plays the same frequency
; 32 frames later from a ring buffer.
; ---- two birds: what the left one says, the right one says too, a little later and in its own voice ----
birds   lda t+1
        cmp #8                  ; not before forty seconds
        bcs +
        rts
+       lda bcnt                ; in the middle of a chirp
        bne _sing
        dec bwait
        beq +
        jmp _echo
+       lda bleft               ; the same chirp again, or another bird word
        bne _again
        jsr rnd
        and #7
        sta word
        tay
        lda wtimes,y
        sta bleft
_again  dec bleft
        ldy word
        lda whigh,y
        sta bf+1
        lda #0
        sta bf
        lda wlen,y
        sta bcnt
        lda wgap,y
        ldx bleft
        bne _gap
        jsr rnd                 ; after a word: fewer in the dark, many in the light
        and #127
        sta tmp
        lda t+1
        asl a
        asl a
        eor #$ff
        lsr a
        clc
        adc tmp
        bcc _gap
        lda #255
_gap    sta bwait
        lda #$01
        sta $d433                       ; AD of the chirp
        lda #$84
        sta $d434                       ; SR
_sing   ldy word
        lda bf
        clc
        adc wdl,y
        sta bf
        lda bf+1
        adc wdh,y
        sta bf+1
        sta $d42f                       ; $d42e/$d42f: chirp frequency
        lda bf
        sta $d42e
        ldx #$11                        ; $11 triangle + gate
        dec bcnt
        bne +
        ldx #$10
+       stx $d432                       ; $10: gate off on the last frame
        lda bf+1
; .byte $2c is the opcode of "bit absolute": it swallows the "lda #0" that
; follows, so the singing path keeps A = frequency high byte, while the jump to
; _echo stores 0 (silence) in the delay line.
        .byte $2c
_echo   lda #0
; Delay line of 33 entries: write at head, advance, read the oldest.
        ldx head                ; the other one hears it 32 pictures later
        sta hist,x
        inx
        cpx #33
        bcc +
        ldx #0
+       stx head
        lda hist,x
        beq _still
; FM frequency number = 2.5 x SID frequency high byte at block 7 (the comment
; on the next line says 2.4, the code adds hi*2 and hi/2).
        sta fon
        sta tmp                 ; 2.4 times the high byte is the FM number
        lsr a
        sta tmp+1
        lda #0
        sta tmp+2
        lda tmp
        asl a
        rol tmp+2
        clc
        adc tmp+1
        sta tmp
        lda tmp+2
        adc #0
        sta tmp+2
        ldy tmp
        lda #$a8                        ; $a8: fnum low of channel 8
        jsr fmw
        lda tmp+2
        ora #$3c
        tay
        lda #$b8                        ; $b8: key on, block 7
        jmp fmw
_still  ldx fon
        beq +
        sta fon
        ldy #$1c                        ; key off
        lda #$b8
        jmp fmw
+       rts
; Bird word tables: repeats, start pitch (high byte), sweep per frame, length in
; frames, pause between repeats.
;             tsee  trill whoop fall  tick  rise  two   long
wtimes  .byte 3,    9,    2,    1,    6,    2,    2,    4
whigh   .byte 214,  176,  120,  236,  228,  150,  196,  170
wdl     .byte <-700,<900, <1500,<-1900,<-300,<1100,<-900,<350
wdh     .byte >-700,>900, >1500,>-1900,>-300,>1100,>-900,>350
wlen    .byte 6,    3,    8,    14,   2,    10,   8,    9
wgap    .byte 5,    2,    9,    20,   3,    12,   7,    6
; rnd: 8 bit shift register with feedback, mixed with the frame counter.
rnd     lda seed
        asl a
        bcc +
        eor #$1d
+       eor t
        sta seed
        rts
padl    .byte 101,139,6,5,5             ; pad notes: fnum low
padh    .byte 47,50,51,54,50            ; pad notes: key on + block + fnum high
tunel   .byte 5,68,178,6,101,5,178      ; tune notes: fnum low
tuneh   .byte 54,54,54,55,55,58,58      ; tune notes: $b0 value
tune    .byte 3,0,2,0,0,0,0,0,1,0,0,0,3,0,4,0,5,0,0,0,0,0,4,0,3,0,0,0,2,0,0,0,1,0,0,0,0,0,0,0,3,0,2,0,0,0,0,0,5,0,0,0,0,0,6,0,0,0,0,0,0,0,0,0,7
ntune = * - tune
; Speed of the rise, one byte per 16 frames (gen.py).
speed   .binary "build/speed.bin"
hist    .fill 34,0                      ; bird delay line
; Page aligned: the voice code builds pointers from page numbers.
        .align 256
tabs    .binary "build/ladder.bin"
