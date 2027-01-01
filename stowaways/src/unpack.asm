; SELF EXTRACTING FRONT END (64tass). BASIC line "2026 SYS2061", then: all RAM, copy the small unpacker
; to $0400 (the screen, which is blanked), move the packed data to the top of memory, unpack from $0801 upward,
; bank I/O back in and jump to START. The stream format is described in pack.c.
; BASIC line, move the packed image to the top, unpack from $0801 up. All memory is RAM meanwhile
; zero page: src/dst read and write pointers, cop copy source, len counter, bits bit buffer, off match offset
src     = $fb                   ; 2, 3 free
dst     = $fd
cop     = $02
len     = $04
bits    = $06
off     = $07
        * = $0801
        ; BASIC line: next line link, line number 2026, token $9e = SYS
        .word lend, 2026
        .byte $9e
        .text "2061"
        .byte 0
lend    .word 0
        ; no interrupts from either CIA (and clear pending ones), screen off, border black
        sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #0
        sta $d011
        sta $d020
        sta $d01a
        ; $01 = $34: 64 KB RAM, no ROM and no I/O, so the image may cover $d000-$dfff and $e000-$ffff
        lda #$34
        sta $01
        cld
        ldx #$ff
        txs
        ldx #0
; copy the unpacker (2 pages) to its run address
-       lda code,x
        sta run,x
        lda code+$100,x
        sta run+$100,x
        inx
        bne -
        jmp run
code
        ; .logical: assembled to run at $0400 although it is stored here in the file
        .logical $0400
; MOVE the packed data up so that it ends at TOP. Done from the last byte down because source and
; destination overlap. X = number of pages.
run     lda #<(data+size)       ; from the last byte down
        sta src
        lda #>(data+size)
        sta src+1
        lda #<TOP
        sta dst
        lda #>TOP
        sta dst+1
        ldx #>(size+255)
        ldy #0
-       dec src+1
        dec dst+1
-       dey
        lda (src),y
        sta (dst),y
        tya
        bne -
        dex
        bne --
        ; src = start of the moved data, dst = $0801
        lda #<(TOP-size)
        sta src
        lda #>(TOP-size)
        sta src+1
        lda #$01
        sta dst
        lda #$08
        sta dst+1
        ; bit buffer $80 = empty (only the marker bit): the first bit1 call loads a byte
        lda #$80
        sta bits
        lda #0
        sta off
        sta off+1
; LITERAL RUN: length, then that many plain bytes. Y stays 0 in the whole decoder.
lits    jsr gamma
        jsr dcount
-       lda (src),y
        sta (dst),y
        inc src
        bne +
        inc src+1
+       inc dst
        bne +
        inc dst+1
+       dex
        bne -
        dec len+1
        bne -
        ; then 1 bit: 1 = new offset follows, 0 = copy again from the last offset
        jsr bit1
        bcs new
        jsr gamma               ; the last distance again
        jmp copy
; NEW OFFSET: high part as a number (256 = end of stream), low byte plain. Stored as minus the distance
; (two's complement), so the copy source is simply dst + off.
new     jsr gamma
        lda len+1
        bne done                ; 256 = end
        lda len                 ; off = -distance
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
; length is stored minus 1
+       jsr gamma
        inc len
        bne copy
        inc len+1
; COPY from dst+off. After a copy: 0 = literals follow, 1 = new offset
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
        inc cop
        bne +
        inc cop+1
+       inc dst
        bne +
        inc dst+1
+       dex
        bne -
        dec len+1
        bne -
        jsr bit1
        bcc lits
        bcs new
; done: I/O visible again, KERNAL and BASIC stay off
done    lda #$35
        sta $01
        jmp START
; Number to len
; interlaced Elias gamma code: start with 1; while the next bit is 0, shift one more bit into the value
gamma   lda #1
        sta len
        ldy #0
        sty len+1
-       jsr bit1
        bcs +
        jsr bit1
        rol len
        rol len+1
        jmp -
; Bit to carry
; next bit of the stream into carry. 'bits' holds the rest of a byte plus a marker 1 bit; when only
; the marker remains (result zero) the next byte is loaded and the marker rotated in behind it.
bit1    asl bits
        bne +
        lda (src),y
        inc src
        bne g1
        inc src+1
g1      sec
        rol a
        sta bits
+       rts
; X = low part, len+1 = pages to go
; length to a loop counter pair: X = low byte count, len+1 = number of 256 byte rounds
dcount  ldx len
        beq +
        inc len+1
+       rts
        ; the unpacker must stay below $0600
        .cerror * > $0600
        .endlogical
data    .binary "build/image.pak"
size    = * - data
