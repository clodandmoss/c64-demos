; Sample voice inside a frame-exact loop: 312 lines, 156 samples a frame, one every 126 cycles
; MODE 1: one voice, 126 cycles of run per sample. MODE 2: two voices in turn, 252 cycles each
; SHOW 1: text display on, so badlines take cycles from the loop
        ; EXPERIMENT (not part of the demo). Tests whether the SID sample method survives inside a timed
        ; loop, and measures it. -D MODE= and SHOW=, -D TONE= sample file.
        .cpu "6502"
SMP     = $4000
; WAVE: $20 saw, $10 triangle: twice the slope in the first half, full level in 126 cycles
wait    .macro          ; burn \1 cycles, 2 or more, X and Y kept
n       = \1
        .if n & 1
        bit $ea
        .rept (n-3)/2
        nop
        .endrept
        .else
        .rept n/2
        nop
        .endrept
        .endif
        .endm
waity   .macro          ; the same with a loop, 12 or more, Y lost
k       = (\1 - 1 - ((\1 - 1) % 5 == 1 ? 6 : 0)) / 5
r       = \1 - 1 - k*5
        ldy #k
-       dey
        bne -
        .if r
        #wait r
        .endif
        .endm
; put: one sample write: frequency high, waveform on, test bit, waveform off
put     .macro          ; \1 = voice base. 26 cycles, last 18 are the three control writes
rd      lda SMP,x
        sta \1+1
        lda #WAVE+1
        sta \1+4
        lda #$09
        sta \1+4
        lda #$01
        sta \1+4
        .endm

        ; BASIC stub, everything off, voices 1 and 2 full sustain and gate
        * = $0801
        .word e, 10
        .byte $9e
        .text "2061",0
e       .word 0
        sei
        lda #$35
        sta 1
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #0
        sta $d01a
        sta $d015
        sta $d011
        ldx #$18
-       sta $d400,x
        dex
        bpl -
        lda #$f0
        sta $d406
        sta $d40d
        lda #$01
        sta $d404
        sta $d40b
        lda #$0f
        sta $d418
; find a fixed raster position (same method as 'sync' in core.asm)
; Find cycle 0 of a line: a read every 64 cycles moves one cycle a line
-       bit $d011
        bpl -
-       bit $d011
        bmi -
        .page
        ldx $d012
s1      inx
        #waity 55
        cpx $d012
        beq s1
; Same place in every line until line 0
s2      #waity 56
        bit $d011
        bpl s2
        bit 0
        #waity 53
s3      #waity 56
        bit $d011
        bmi s3
        .endpage
        ldx #0
        #waity 40
        jmp it
        .align 256
it
        ; MODE 3: a sample every line. MODE 1: every 2 lines (what the demo uses). MODE 2: two voices in turn
        .if MODE == 3
v1      #put $d400
        lda bars,x
        sta $d020
        #waity 63-26-8
v2      #put $d400
        #waity 63-26-7
        inx
        cpx #155
        bne it
v3      #put $d400
        #waity 63-26
v4      #put $d400
        ldy v1.rd+2
        lda nxt-$40,y
        sta v1.rd+2
        sta v3.rd+2
        lda nxt2-$40,y
        sta v2.rd+2
        sta v4.rd+2
        .rept 1
        nop
        .endrept
        ldx #0
        jmp it
        .elsif MODE == 1
v1      #put $d400
        lda bars,x
        sta $d020
        #waity 63-8
        lda bars2,x
        sta $d020
        #waity 126-26-8-(63-8)-8-7
        inx
        cpx #155
        bne it
v2      #put $d400
        ldy v1.rd+2
        lda nxt-$40,y
        sta v1.rd+2
        sta v2.rd+2
        #waity 126-26-16-2-3
        ldx #0
        jmp it
        .else
v1      #put $d400
        lda bars,x
        sta $d020
        #waity 63-8
        lda bars2,x
        sta $d020
        #waity 126-26-8-(63-8)-8-2
        inx
v2      #put $d407
        lda bars,x
        sta $d020
        #waity 63-8
        lda bars2,x
        sta $d020
        #waity 126-26-8-(63-8)-8-7
        inx
        cpx #154
        bne it
v3      #put $d400
        ldy v1.rd+2
        lda nxt-$40,y
        sta v1.rd+2
        sta v2.rd+2
        sta v3.rd+2
        #waity 126-26-20-2
        inx
v4      #put $d407
        lda v1.rd+2
        sta v4.rd+2
        #waity 126-26-8-2-3
        ldx #0
        jmp it
        .endif
        .cerror (>it) != (>*), "loop crosses a page"
        ; sample page sequence tables
        .align 256
nxt     .for i = 0, i < 24, i += 1
        .byte i == 23 ? $40 : $41+i
        .next
nxt2    .for i = 0, i < 24, i += 1
        .byte i == 23 ? $60 : $61+i
        .next
        .align 256
bars    .for i = 0, i < 156, i += 1
        .byte [0,6,11,4,14,3,13,1,13,3,14,4,11,6,0,0][i & 15]
        .next
        .align 256
bars2
        .for i = 0, i < 156, i += 1
        .byte [0,9,2,8,10,7,1,1,7,10,8,2,9,0,0,0][i & 15]
        .next
        ; data: sine pages from tone.py
        * = SMP
        .binary TONE
