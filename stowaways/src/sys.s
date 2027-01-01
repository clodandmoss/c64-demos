; ==== SYSTEM LAYER (ca65). Linked with main.c (world), net.s (brain) and, by .include, sound.s. ====
; Holds: program start and interrupt vectors, the raster interrupt (screen split, colours, sprites, sound,
; keys, water animation), a breadth first path search, and a read from RAM under the I/O chips.
; Names starting with _ are visible to C.
; Start, interrupt, sound, path search, keys
        .export _main_start, _bfs, _bfsgoal, _dirp, _tgx, _tgy, _pose, _face, _hvis, _fvis, _frames, _bg, _sbuf, _sgo, _spk, _spkn, _sfx, _rainv, _key, _hum, _night, _moving, _raster, _scol
        .importzp _ri
        .import _rs, _main, _at, _songs, _shapes, __STACK_TOP__
        .importzp sp, ptr1, ptr2, ptr3, tmp1
; VIC-II sprite registers start
SPX     = $d000

        .segment "START"
; START: called by the unpacker. Interrupts off, CIA interrupts off, $01 = $35 (RAM everywhere except I/O).
_main_start:
        sei
        cld
        ldx #$ff
        txs
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda #0
        sta $d01a
        sta $d011
        sta $d015
        sta $d020
        lda #$35
        sta $01
        ; random seeds from the jiffy clock, CIA timer and raster line. _rs+1 patches the operand of the
        ; 'eor #' inside _rnd8 (net.s), _ri is its table index.
        lda $a2                 ; every start is another life
        eor $dc04
        eor $d012
        sta _rs+1
        lda $dc05
        eor $dc04
        sta _ri
        ; own vectors in RAM at $fffa/$fffe (KERNAL is banked out)
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        ldx #0
        txa
:       sta $80,x
        inx
        cpx #$20
        bne :-
        ; cc65 C stack pointer
        lda #<__STACK_TOP__
        sta sp
        lda #>__STACK_TOP__
        sta sp+1
        ; CIA1 port A = output (keyboard columns), port B = input (rows)
        lda #$ff
        sta $dc02
        lda #0
        sta $dc03
        jsr sinit
        ; $dd00 bits 0-1 = 11: VIC bank 0 ($0000-$3fff). $d016 = 40 columns, no multicolour.
        lda $dd00
        ora #3
        sta $dd00
        lda #8
        sta $d016
        ; raster interrupt at line 217. $d011 = $5b: EXTENDED COLOUR MODE on, screen on, 25 rows, YSCROLL 3.
        ; ECM: the top two bits of each screen code pick one of 4 background colours, leaving 64 characters.
        lda #217
        sta $d012
        lda #$5b
        sta $d011
        ; $d01a bit 0: raster interrupt on. $d019 write 1: acknowledge.
        lda #1
        sta $d01a
        sta $d019
        ldx #7
        lda #0
        sta $d017
        sta $d01b
        sta $d01c
        sta $d01d
        cli
        jmp _main
        .segment "CODE"
; NMI (RESTORE key) does nothing
nmi:    rti

; ---------------------------------------------------------------- path search
; _bfs: flood the 40x21 map from the goal (bfsgoal) until the walker's tile (bfsfrom) is reached. Each tile
; gets the direction to step towards the goal. Queue of 256 positions split in low ($0200) and high ($0300)
; bytes, indexed by 8 bit counters qh/qt that wrap. The border of the island is water, so no edge checks.
; From the goal outwards until the walker at _dirp+start is reached. at: 0 to 127 can be walked, 128 and up not
        .segment "BSS"
_bfsgoal: .res 2                ; goal, position in the map
_bfsfrom: .res 2
        .export _bfsfrom
        .segment "ZEROPAGE": zeropage
qh:     .res 1
qt:     .res 1
pp:     .res 2
dp:     .res 2
fromd:  .res 2
_dirp:  .res 2                  ; map of directions, 840 bytes
        .segment "CODE"
; Return 1 when a way was found. Directions: 1 left, 2 right, 3 up, 4 down (towards the goal)
; clear the direction map: 3 pages + 72 bytes = 840
_bfs:   lda _dirp
        sta dp
        lda _dirp+1
        sta dp+1
        ldx #3
        ldy #0
        tya
:       sta (dp),y
        iny
        bne :-
        inc dp+1
        dex
        bne :-
:       sta (dp),y
        iny
        cpy #<840
        bne :-
        lda _dirp
        clc
        adc _bfsfrom
        sta fromd
        lda _dirp+1
        adc _bfsfrom+1
        sta fromd+1
        lda #1
        sta qt
        lda #0
        sta qh
        lda _bfsgoal
        sta QL
        lda _bfsgoal+1
        sta QH
        lda _dirp
        clc
        adc _bfsgoal
        sta dp
        lda _dirp+1
        adc _bfsgoal+1
        sta dp+1
        ; 5 marks the goal itself (not 0, so it is not visited again)
        lda #5
        ldy #0
        sta (dp),y
@loop:  ldx qh
        cpx qt
        bne :+
        lda #0                  ; no way
        tax
        rts
; take the next position from the queue and subtract 40: (ptr),y with y = 0/39/41/80 then
; reaches the up, left, right and down neighbour without negative offsets
:       lda QL,x
        sec
        sbc #40
        sta pp
        lda QH,x
        sbc #0
        sta pp+1
        inc qh
        lda pp                  ; pp = place in at, dp = place in the direction map, both one row up
        clc
        adc _dirp
        sta dp
        lda pp+1
        adc _dirp+1
        sta dp+1
        lda pp
        clc
        adc #<_at
        sta ptr3
        lda pp+1
        adc #>_at
        sta ptr3+1
        ldy #0                  ; the tile above goes down
        lda #4
        jsr try
        ldy #39
        lda #2
        jsr try
        ldy #41
        lda #1
        jsr try
        ldy #80
        lda #3
        jsr try
        ; has the flood reached the walker?
        ldy #0
        lda (fromd),y
        beq @loop
        lda #1
        ldx #0
        rts
; try: if the neighbour has no direction yet and is walkable (bit 7 of 'at' clear), store direction A
; and append it to the queue
try:    sta tmp1
        lda (dp),y
        bne tryno
        lda (ptr3),y
        bmi tryno
        lda tmp1
        sta (dp),y
        ldx qt
        tya
        clc
        adc pp
        sta QL,x
        lda pp+1
        adc #0
        sta QH,x
        inc qt
tryno:  rts
QL      = $0200                 ; 256 places wait at most
QH      = $0300

; u8 under(p): read a byte from the RAM hidden under $d000. $01 = $34 for one instruction, interrupts off
; because the interrupt needs the I/O registers.
; Byte at A/X from the RAM under the I/O chips
        .export _under
_under: sta ptr1
        stx ptr1+1
        ldy #0
        sei
        dec $01
        lda (ptr1),y
        inc $01
        cli
        ldx #0
        rts

; ---- raster interrupt, two per frame: line 217 (switch to the text area) and line 250 (all frame work) ----
; ---------------------------------------------------------------- interrupt
        .segment "BSS"
_tgx:   .res 4                  ; where the two are going, pixels
_tgy:   .res 2
_pose:  .res 2                  ; 0 awake, 1 asleep
_face:  .res 2
_moving: .res 2
_hvis:  .res 2                  ; colour of what is held + 128, 0 = nothing
_fvis:  .res 2                  ; the same for a feeling
_bg:    .res 4                  ; four ground colours
_frames: .res 1
_raster: .res 1
_scol:  .res 2                  ; colours of the two
_night: .res 1
; curx/cury: current sprite positions (they glide 1 pixel per frame towards _tgx/_tgy)
curx:   .res 4
cury:   .res 2
msbs:   .res 1
        .segment "ZEROPAGE": zeropage
ia:     .res 1
ix:     .res 1
iy:     .res 1
i1:     .res 1
i2:     .res 1
i3:     .res 1
ip:     .res 2

        .segment "CODE"
; registers are saved in zero page (faster than the stack)
irq:    sta ia
        stx ix
        sty iy
        lda #1
        sta $d019
        ; which of the two interrupts is this?
        lda $d012
        cmp #240
        bcs vb
        ; line 217, bottom of the island: short delay to get to the end of the line, then normal text mode
        ; ($d011 = $1b, ECM off), charset at $2800 ($d018 = $1a, screen stays $0400), black background
        ldx #7                  ; text below the island
:       dex
        bne :-
        lda #$1b
        ldx #$1a
        ldy #0
        sta $d011
        stx $d018
        sty $d021
        lda #250
        sta $d012
        jmp out
; line 250, below the picture: set up the island again: ECM on, charset $2000 ($d018 = $18),
; 4 background colours $d021-$d024, then sprites, sound, keys, water animation
vb:     lda #217
        sta $d012
        lda #$5b
        sta $d011
        lda #$18
        sta $d018
        ldx #3
:       lda _bg,x
        sta $d021,x
        dex
        bpl :-
        jsr sprites
        jsr sound
        jsr keys
        jsr water
        inc _frames
out:    lda ia
        ldx ix
        ldy iy
        rti

; Sprites per creature X (0 Clod, 1 Moss). Sprite use:
;   0 Clod dark parts, 1 Clod body, 2 Moss dark parts, 3 Moss body (two stacked one colour sprites)
;   4 / 5 held thing of Clod / Moss, 6 / 7 feeling above the head of Clod / Moss
; Creature X: one pixel nearer to where it is going, then its four sprites
sprites:
        lda #0
        sta msbs
        ldx #1
@c:     txa
        asl a
        tay
        ; 16 bit compare of current x with target x (cmp low, sbc high), then one pixel left or right
        lda curx,y
        cmp _tgx,y
        lda curx+1,y
        sbc _tgx+1,y
        bcs @ge
        lda curx,y              ; to the right
        adc #1
        sta curx,y
        bcc @y
        lda #1
        sta curx+1,y
        bne @y
@ge:    lda curx,y
        cmp _tgx,y
        bne @l
        lda curx+1,y
        cmp _tgx+1,y
        beq @y
@l:     lda curx,y
        bne :+
        sta curx+1,y            ; 256 to 255
:       sec
        sbc #1
        sta curx,y
@y:     lda cury,x
        cmp _tgy,x
        beq @put
        bcc :+
        dec cury,x
        bcs @put
:       inc cury,x
; sprite Y positions = map pixel y + 43 (held thing 3 lower, feeling 38 below the map y)
@put:   lda cury,x              ; body and eyes
        clc
        adc #43
        cpx #1
        beq :+
        sta $d001
        sta $d003
        adc #3
        sta $d009
        lda cury
        adc #38
        sta $d00d
        jmp :++
:       clc
        sta $d005
        sta $d007
        adc #3
        sta $d00b
        lda cury+1
        clc
        adc #38
        sta $d00f
; X = map pixel x + 16, computed as 16 bit (i1 low, i2 bit 8)
:       lda curx,y
        clc
        adc #16
        sta i1
        lda curx+1,y
        adc #0
        sta i2
        ; held thing offset: 6 - face*12 = +6 (facing right) or -6 (facing left); i3/ip = 16 bit result
        lda _face,x             ; held thing in front
        asl a
        adc _face,x
        asl a
        asl a
        eor #$ff
        sec
        adc #6                  ; 6 or -6
        sta i3
        bpl :+
        lda #$ff
        ; $2c = opcode BIT abs: it swallows the following 'lda #0', a two byte "skip"
        .byte $2c
:       lda #0
        sta ip
        lda i3
        clc
        adc i1
        sta i3
        lda ip
        adc i2
        sta ip
        ; store X registers and collect bit 8 of each sprite X for $d010 (bit n = sprite n)
        cpx #1
        beq @moss
        lda i1
        sta $d000
        sta $d002
        sta $d00c
        lda i3
        sta $d008
        lda msbs
        lsr i2
        bcc :+
        ora #%01000011
:       lsr ip
        bcc :+
        ora #%00010000
:       sta msbs
        jmp @shape
@moss:  lda i1
        sta $d004
        sta $d006
        sta $d00e
        lda i3
        sta $d00a
        lda msbs
        lsr i2
        bcc :+
        ora #%10001100
:       lsr ip
        bcc :+
        ora #%00100000
:       sta msbs
; pick the sprite picture: sleeping = frame 4, walking = frame 0/2 every 8 video frames
@shape: lda _pose,x
        beq :+
        lda #4
        bne :++
:       lda _moving,x
        beq :+
        lda _frames
        and #8
        lsr a
        lsr a
:       cpx #1
        beq :+
        clc                     ; Clod: 0 to 5
        ; sprite pointers live at screen+$3f8 = $07f8. Lower sprite number is in front, so the dark parts
        ; (odd picture) go to the lower number.
        adc #SHP
        sta $07f9
        adc #1
        sta $07f8
        jmp @next
:       sta i1
        lda _face+1
        beq :+
        lda #6
:       clc
        adc #SHP+6
        adc i1
        sta $07fb
        adc #1
        sta $07fa
@next:  dex
        bmi :+
        jmp @c
; $d010 = X bit 8, sprites 4..7 pointers are the icon sprites built by icon() in main.c
:       lda msbs
        sta $d010
        lda #SHP+18
        sta $07fc
        lda #SHP+19
        sta $07fd
        lda #SHP+20
        sta $07fe
        lda #SHP+21
        sta $07ff
        ; colours: dark parts black, bodies in the creature colour (_scol)
        lda #0
        sta $d027
        sta $d029
        lda _scol
        sta $d028
        lda _scol+1
        sta $d02a
        ; enable: 4 body sprites always, held/feeling sprites only when their colour byte is not 0
        lda #%00001111
        ldx _hvis
        beq :+
        stx $d02b
        ora #16
:       ldx _hvis+1
        beq :+
        stx $d02c
        ora #32
:       ldx _fvis
        beq :+
        stx $d02d
        ora #64
:       ldx _fvis+1
        beq :+
        stx $d02e
        ora #128
:       sta $d015
        rts
SHP     = $2200/64

; water: every 16 frames roll the 8 pixel rows of the wave character; 7 frames later swap the two
; fire characters. All water/fire on screen animates for free because they are characters.
; Water moves, fire burns
WAVE    = $2000+4*8
water:  lda _frames
        and #15
        bne :++
        lda WAVE+7
        pha
        ldx #6
:       lda WAVE,x
        sta WAVE+1,x
        dex
        bpl :-
        pla
        sta WAVE
        rts
:       cmp #7
        bne :++
        .import _ktile
        ldx #7                  ; swap the two pictures of the fire
:       lda FIRE1,x
        ldy FIRE2,x
        sta FIRE2,x
        tya
        sta FIRE1,x
        dex
        bpl :-
:       rts
        .include "build/fire.inc"

; keyboard scan: one matrix column to $dc00, row bit from $dc01 (0 = pressed). Table order: keys
; 1 to 9, then F1. _key is set once per press (klast remembers the held key).
; ---------------------------------------------------------------- keys 1 to 9 and F1: _key = 1 to 10 once
        .segment "BSS"
_key:   .res 1
klast:  .res 1
        .segment "CODE"
keys:   ldx #9
@k:     lda kl,x
        sta $dc00
        lda $dc01
        and kb,x
        beq @hit
        dex
        bpl @k
        lda #0
        sta klast
        rts
@hit:   inx
        cpx klast
        beq :+
        stx klast
        stx _key
:       rts
kl:     .byte $7f,$7f,$fd,$fd,$fb,$fb,$f7,$f7,$ef,$fe
kb:     .byte 1,8,1,8,1,8,1,8,1,16

        .include "sound.s"
        .export __STARTUP__ : absolute = 1
