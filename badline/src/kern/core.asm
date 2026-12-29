; ==== THE RESIDENT CORE, $0801 up to PART ($1400). Stays in memory for the whole demo. ====
; BASIC start, SID init, music player (interrupt form), change of parts, unpacker, and the exact
; start of the woven frames. The parts (city, steal, ice, out) are loaded at PART and call back in here.
; Build: link.py assembles it twice (first with dummy PACKn addresses), exports some labels to core.inc.
; BADLINE, the part that stays: player, unpacker, change of parts, start of a frame on its exact cycle
        .cpu "6502"
        .include "zp.inc"
        .include "macros.inc"
        ; BASIC line "10 SYS2061"
        * = $0801
        .word e, 10
        .byte $9e
        .text "2061",0
e       .word 0
        ; no interrupts from the CIAs, $01 = $35: all RAM plus I/O, so vectors at $fffe are ours
        sei
        cld
        ldx #$ff
        txs
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$35
        sta 1
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        ; silence: all SID registers 0, raster interrupt and sprites off
        ldx #$18
        lda #0
        sta $d01a
        sta $d015
-       sta $d400,x
        dex
        bpl -
        ; then a few fixed registers from the sidr (register) / sidv (value) tables
        ldx #sidn-1
-       ldy sidr,x
        lda sidv,x
        sta $d400,y
        dex
        bpl -
        ; clear zero page 2..97
        ldx #95
        lda #0
-       sta 2,x
        dex
        bpl -
        ; samples and register streams start at page PAGES ($4000)
        lda #>PAGES
        sta smp+1
        sta nsmp
        ; ten song stream pointers sng+0..sng+19. Low byte = 160: the register values of one bar stand
        ; behind the 156 samples in the same page. High byte = page, set by the player from seq.
        ldx #18
        ldy #9
-       lda #160
        sta sng,x
        lda seqs,y
        sta sng+1,x
        dex
        dex
        dey
        bpl -
        ; AT = 0 is the real demo. AT = 1..4 builds a test version that starts just before that part.
        .if AT == 0
        jmp BOOT
        .else           ; test build: from the bar before part AT
        lda #[4,21,30,39][AT-1]
        sta bar
        ldx bar
        .for k = 0, k < 10, k += 1
        lda seq+64*k,x
        sta sng+2*k+1
        .next
        lda #AT-1
        sta part
        lda #0
        sta $d011
        jsr music
        jmp goon
        .endif
; $d406 SR voice 1, $d404 gate voice 1, $d40a/$d411 pulse widths, $d40c/$d40d voice 2 envelope,
; $d417 = $f2: resonance 15, voice 2 (acid line) filtered. $d418 = $1f: volume 15, low pass.
sidr    .byte 6,4,10,17,12,13,23,24
sidv    .byte $f0,1,8,2,6,$f6,$f2,$1f
sidn    = * - sidv
seqs    .for k = 0, k < 10, k += 1
        .byte SEQ0[k*64]
        .next
SEQ0    = binary("../build/seq.bin")

; PLAY: one frame of music: write 9 SID registers from the streams, then advance pos (0..91) and bar.
; Voice 1 = samples (not written here), voice 2 = acid line, voice 3 = hats / arpeggio / riser.
; Stream k (1..9) is read through sng+2k. The woven frames do the same work (weave.py player()).
; Registers of this frame, then the next position. Same work as in the woven frames
; .for unrolls this into 9 fixed lda (zp),y / sta pairs: no loop, so the time never varies
play    ldy pos
        .for k, r in [(7,$d413),(8,$d414),(0,$d407),(1,$d408),(2,$d40b),(3,$d416),(4,$d40e),(5,$d40f),(6,$d412)]
        lda (sng+2*k+2),y
        sta r
        .next
        ; next position: carry[pos] is 1 only at the end of the bar, nbar[] wraps the song to its loop bar
        ldx pos
        lda carry,x
        clc
        adc bar
        tay
        lda nbar,y
        sta bar
        lda next,x
        sta pos
        ldx bar
        .for k = 0, k < 10, k += 1
        lda seq+64*k,x
        sta sng+2*k+1
        .next
        ldx pos
        lda beatpos,x
        sta fib
        ; nsmp = the sample page to play in the NEXT frame
        ldy pos
        lda (sng),y
        sta nsmp
        rts

; raster interrupt used between the woven parts (boot, unpacking). Saves $01 because it can hit
; while the unpacker has I/O banked out. Writing $35 to $d019 also acknowledges (bit 0 set).
irq     pha
        txa
        pha
        tya
        pha
        lda 1
        pha
        lda #$35
        sta 1
        sta $d019
        jsr play
        pla
        sta 1
        pla
        tay
        pla
        tax
        pla
        rti

; start the interrupt player: raster line 16, the same line where woven frames start
; Music by interrupt at line 16, from now on
music   lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #16
        sta $d012
        lda $d011
        and #$7f
        sta $d011
        lda #1
        sta $d019
        sta $d01a
        cli
        rts

; partend: a woven frame jumps here when the player set 'left'. Screen and sprites off, back to
; interrupt music, unpack the next part while the drumless bar plays, then call its init.
; End of a part, line 16: a bar without drums. The data of the next part passes over the screen
partend lda #0
        sta $d011
        sta $d015
        sta $d020
        sta $d021
        jsr play
        jsr music
goon    inc part
        ldx part
        lda partlo-1,x
        sta seg
        lda parthi-1,x
        sta seg+1
        ; high byte 0 in the table = nothing to unpack (part 1 is already in place)
        beq nopack
        ; part 4 is partly stored under $d000: copy that out first
        cpx #4
        bne +
        jsr under
+       jsr unpack
nopack  lda #0
        sta $d020
        sta left
        ; PART = "jmp init" of the loaded part
        jsr PART
; Last frame of the bar: its notes come from the interrupt, the rest of the time is for the start
; wait for the last frame of the bar, then stop the interrupt and go to the cycle exact start
enter   lda pos
        cmp #91
        bne enter
-       lda pos
        bne -
        sei
        lda #0
        ; $ffff is what the VIC shows in idle state (open border) in bank 3; it is also the IRQ vector
        sta $d01a
        sta $ffff       ; idle pattern of an open border, the vector comes back in music
        lda #1
        sta $d019
        lda nsmp        ; samples of the first frame
        sta smp+1
        jmp sync

; Part 4 is partly stored in the RAM below the chips: fetch it in small bites, the music must be able to come in
; copy $d100-$dfff (RAM under I/O) to $8100: 32 bytes per step with interrupts off, so the
; player interrupt is never delayed much. The .page numbers are patched (inc ufrom+2 / uto+2).
under   ldx #15
u1      ldy #0
u2      sei
        lda #$34
        sta 1
-
ufrom   lda $d100,y
uto     sta $8100,y
        iny
        tya
        and #31
        bne -
        lda #$35
        sta 1
        cli
        tya
        bne u2
        inc ufrom+2
        inc uto+2
        dex
        bne u1
        rts

; unpacker, same stream format as pack.c. seg = list of (target address, packed stream) pairs
; seg: target address, stream, target address, stream ... High byte 0 of a target: the low byte is the page to go on, 0 ends it
unpack  ldy #0
        lda (seg),y
        sta dst
        iny
        lda (seg),y
        sta dst+1
        bne +
        lda dst         ; 0 page: go on at another page, or the end
        beq done
        sta seg+1
        lda #0
        sta seg
        jmp unpack
done    rts
+       lda seg
        clc
        adc #2
        sta src
        lda seg+1
        adc #0
        sta src+1
        ; Y is the running low index into both src and dst, so copies are fast
        ldy #0
        lda #$80
        sta bits
        lda #$ff        ; distance 1 to begin with
        sta off
        sta off+1
lits    jsr gamma
        jsr dcount
-       lda (src),y
        sta (dst),y
        iny
        bne +
        inc src+1
        inc dst+1
+       dex
        bne -
        dec len+1
        bne -
        tya
        clc
        adc src
        sta src
        bcc +
        inc src+1
+       jsr moved
        jsr bit1
        bcs new
        jsr gamma       ; the last distance again
        jmp copy
new     jsr gamma
        lda len+1
        bne segend      ; 256 = end
        lda len         ; off = -distance
        sec
        sbc #1
        eor #$ff
        sta off+1
        lda (src),y
        eor #$ff
        sta off
        inc src
        bne +
        inc src+1
+       jsr gamma
        inc len
        bne copy
        inc len+1
copy    lda dst
        clc
        adc off
        sta cop
        lda dst+1
        adc off+1
        sta cop+1
        jsr dcount
-       lda (cop),y
        sta (dst),y
        iny
        bne +
        inc cop+1
        inc dst+1
+       dex
        bne -
        dec len+1
        bne -
        jsr moved
        jsr bit1
        bcc lits
        bcs new
moved   tya             ; Y bytes further
        clc
        adc dst
        sta dst
        bcc +
        inc dst+1
+       ldy #0
        rts
segend  lda src
        sta seg
        lda src+1
        sta seg+1
        jmp unpack
; Number to len
; gamma: interlaced Elias number into len / len+1
gamma   ldy #0
        sty len+1
        lda #1
-       asl bits
        bne +
        jsr fetch
+       bcs +
        asl bits
        bne g1
        jsr fetch
g1      rol a
        rol len+1
        bcc -
+       sta len
        rts
; Bit to carry
bit1    asl bits
        beq fetch
        rts
; Next eight bits, the first one to carry, A stays. The data shows on the border
; one byte of packed data also tints the border: the "data passes over the screen"
fetch   tax
        lda (src),y
        and #6
        sta $d020
        lda (src),y
        inc src
        bne +
        inc src+1
+       sec
        rol a
        sta bits
        txa
        rts
; X = low part, len+1 = pages to go
dcount  ldx len
        beq +
        inc len+1
+       rts
        ; ---- SYNC: stable start of a frame without any interrupt jitter ----
        ; .page: assembler error if a branch loop would cross a page (that would cost a cycle)
        .align 256
sync
        .page
        ; loop 1 takes 64 cycles, one more than a PAL line: the read of $d012 slides one cycle per line
        ; until it lands just before the line change. From there the cycle position is known.
        ldx $d012       ; a read every 64 cycles moves one cycle a line, until the line changes a cycle early
s1      inx
        ldy #10
-       dey
        bne -
        nop
        nop
        cpx $d012
        beq s1          ; next instruction starts in cycle 4
; loops 2 and 3 take exactly 63 cycles: stay at that cycle while waiting for raster line 256, then 0
s2      ldy #11
-       dey
        bne -
        bit $d011
        bpl s2          ; line 257, cycle 3
s3      ldy #11
-       dey
        bne -
        bit $d011
        bmi s3          ; line 1, cycle 2
        ; 13 more lines
        ldx #13
-       ldy #11
-       dey
        bne -
        nop
        dex
        bne --
        nop             ; line 14, cycle 5
        .endpage
        ; $d011 and sprite enables of the part, then burn to exactly line 16 cycle 1
        lda d11
        sta $d011
        lda d15         ; sprites only now: their fetches would shift the search above
        sta $d015
        #burn 63+63-4-14-6
        jmp PART+3      ; line 16, cycle 1

        .include "../build/tables.inc"
        .align 256
seq     .binary "../build/seq.bin"
; addresses of the packed parts, filled in by link.py with -D PACKn=
partlo  .byte <PACK1, <PACK2, <PACK3, <PACK4
parthi  .byte >PACK1, >PACK2, >PACK3, >PACK4
        ; build error when the core grows into the part area
        .cerror * > PART, "core too long"
