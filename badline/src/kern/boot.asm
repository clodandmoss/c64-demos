; ==== PART 0 "boot", at BOOTAT = $a400 (-D BOOT). Music runs from the interrupt here. ====
; Fake BASIC screen that types a script, then FLD (flexible line distance) tears the text apart.
; Part 0: the BASIC screen. A script types, then the rows are pushed apart by delayed badlines (FLD)
        .cpu "6502"
        .include "zp.inc"
        .include "macros.inc"
        .include "../build/core.inc"
scr     = t0            ; screen position
scp     = t0+2          ; script
wt      = t0+4
fast    = t0+5
nb      = t0+6          ; line of the next badline
row     = t0+7
lastf   = t0+8
amp     = t0+9
lstart  = t0+10         ; start of the row that is typed
        * = BOOTAT
        ; VIC bank 0, screen $0400, upper case / graphics character set, KERNAL look colours
        lda $dd00
        ora #3
        sta $dd00
        lda #$15
        sta $d018
        lda #$c8
        sta $d016
        lda #14
        sta $d020
        lda #6
        sta $d021
        ; clear screen and colour RAM, print the two power-on lines
        ldx #0
-       lda #32
        .for k = 0, k < 4, k += 1
        sta $0400+k*250,x
        .next
        lda #14
        .for k = 0, k < 4, k += 1
        sta $d800+k*250,x
        .next
        inx
        bne -
        ldx #39
-       lda head,x
        sta $0400+40,x
        lda head+40,x
        sta $0400+120,x
        dex
        bpl -
        lda #<($0400+200)
        sta scr
        sta lstart
        lda #>($0400+200)
        sta scr+1
        sta lstart+1
        lda #<script
        sta scp
        lda #>script
        sta scp+1
        lda #1
        sta wt
        lda #$1b
        sta $d011
        jsr music
; one frame per loop: bars 0-1 type, bar 2 jolts, bar 3 falls apart, bar 4 leaves
frame   lda bar
        cmp #4          ; the bar without drums has begun
        bne +
        jmp out
+       jsr type
; gap[row] = extra raster lines before that character row
; how far apart the rows are now
        ldx #24
        lda #0
-       sta gap,x
        dex
        bpl -
        lda bar
        cmp #2
        bcc draw
        bne fall
        ldx fib         ; bar 2: a jolt with every beat, at another row
        lda jolt,x
        ldy pos
        ldx cutrow,y
        sta gap,x
        lsr a
        sta gap+3,x
        jmp draw
fall    lda pos         ; bar 3: everything comes apart
        lsr a
        lsr a
        sta amp
        ldx #24
-       txa
        clc
        adc pos
        and #7
        cmp #3
        lda amp
        bcs +
        lsr a
+       sta gap,x
        dex
        bpl -
        lda pos
        sta gap
; $33 = 51 = first badline with YSCROLL 3
draw    lda #$33
        sta nb
        lda #$1b
        sta $d011
        ldx #0
; FLD: just before the line where the VIC would start the next row (badline: line AND 7 = YSCROLL),
; change YSCROLL to the following line. The row is postponed one line each time.
rows    ldy gap,x
        beq show
; $d016 wobbles the text horizontally while it is pushed down
push    lda nb          ; one line before the badline: move it one line on
        sec
        sbc #1
-       cmp $d012
        bne -
        lda shift,y
        sta $d016
        inc nb
        lda nb
        and #7
        ora #$18
        sta $d011
        lda nb
        cmp #246
        bcs bottom
        dey
        bne push
show    lda nb
-       cmp $d012
        bne -
        lda #$c8
        sta $d016
        lda nb
        clc
        adc #8
        sta nb
        bcs bottom
        cmp #246
        bcs bottom
        inx
        cpx #25
        bne rows
; wait for the next frame: raster bit 8 of $d011 set, then clear
bottom  lda #251
-       cmp $d012
        bne -
        lda #$c8
        sta $d016
-       bit $d011
        bpl -
-       bit $d011
        bmi -
        jmp frame
out     lda #0
        sta $d011
        sta $d020
        sta $d021
        jmp goon

; the typing script
; Script: character, or $80+n wait n frames, $0d new line, $01 fast, $02 slow, 0 end
type    dec wt
        beq +
        rts
+       lda #1
        sta wt
tnext   ldy #0
        lda (scp),y
        beq tend
        inc scp
        bne +
        inc scp+1
+       cmp #1
        beq tfast
        cmp #2
        beq tslow
        cmp #$0d
        beq tline
        ; bytes $40 and up are lower case letters in the source: AND $1f makes screen codes
        cmp #$80
        bcs twait
        cmp #$40
        bcc +
        and #$1f
+       ldy #0
        sta (scr),y
        inc scr
        bne +
        inc scr+1
+       lda #$a0        ; cursor
        sta (scr),y
        lda fast
        bne tnext
        lda #2
        sta wt
tend    rts
tfast   sta fast
        bne tnext
tslow   lda #0
        sta fast
        beq tnext
twait   and #$7f
        sta wt
        rts
tline   lda #32
        ldy #0
        sta (scr),y
        lda lstart
        clc
        adc #40
        sta lstart
        sta scr
        lda lstart+1
        adc #0
        sta lstart+1
        sta scr+1
        jmp tnext
        .enc "screen"
head    .text "    **** commodore 64 basic v2 ****     "
        .text " 64k ram system  38911 basic bytes free "
        .enc "none"
script  .byte 1
        .text "ready.",13,2
        .byte $80+16
        .text 'load"badline",8,1',13
        .byte $80+6,13,1
        .text "searching for badline",13
        .byte $80+8
        .text "loading",13
        .byte $80+14
        .text "ready.",13,2
        .text "run",13
        .byte $80+4,13,1
        .text "?stolen cycles  error",13
        .byte $80+8
        .text "  line    : every eighth",13
        .text "  missing : 40 of 63",13
        .text "  taken by: vic-ii",13
        .byte $80+10
        .text "ready.",13,2
        .byte $80+10
        .text "take them back",13
        .byte 0
; jolt = gap per frame of the beat, shift = $d016 values, cutrow = which row jolts per frame of the bar
jolt    .byte 12,11,10,8,7,6,5,4,4,3,3,2,2,1,1,1,0,0,0,0,0,0,0
shift   .byte $c8,$cb,$c8,$ce,$c9,$cf,$c8,$ca,$cd,$c8,$cc,$cf,$c9,$c8,$ce,$ca
        .for i = 0, i < 80, i += 1
        .byte $c8+((i*5) & 7)
        .next
cutrow  .for i = 0, i < 92, i += 1
        .byte [5,8,12,3][i/23]
        .next
gap     .fill 29
