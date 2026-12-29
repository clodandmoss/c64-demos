; ============================================================================
; curtain-call/main.asm : top file and boot. 64tass assembles this; it includes
; zp.inc, build/map.inc, sing.asm (choir) and stage.asm (picture), and pulls in
; the binary character set and sprites.
; After boot nothing runs in the foreground ("jmp *"): the whole show is the
; raster interrupt in stage.asm.
;
; Memory (VIC bank 3, $c000-$ffff)
;   $c000  screen      $c800  character set     $e000  sprites (under KERNAL)
;   $d800  colour RAM
; Sprite pointer = (address - $c000) / 64, so $e000 is sprite $80.
; ============================================================================
; CURTAIN CALL: Moss, Clod, the baker and the skull sing the night to its end. Three SIDs and FM
        * = $0801
; BASIC line "2026 SYS2061" ($080d)
        .word _e, 2026
        .byte $9e
        .text "2061"
        .byte 0
_e      .word 0
        jmp boot

SCR     = $c000
CHARS   = $c800
SPR     = $e000                 ; under the kernal  ; sprite shapes live in RAM under the KERNAL ROM
P0      = $80                   ; number of the first sprite: moon, clock 1 to 8, cat, cat, eyes, star
P1      = P0+13                 ; four bodies, four times five mouths, sun
SUN     = P1+24
SUNX    = 120                           ; last generated sprite (cast.py): the sun
GROUND  = 122                   ; first line of the low house
                                        ; y of the sprite that is just hidden behind the low roof
; zero page of the stage (the choir's is in zp.inc)
band    = $02                           ; current colour band of the raster interrupt
frm     = $03                           ; frame counter
phase   = $04                   ; 0 they come, 1 they sing, 2 they bow
cntl    = $05                           ; 16 bit timer of the current phase
cnth    = $06
osyl    = $07                           ; syllable that is lit on screen
line    = $08                           ; text line of the song (0..13)
stage   = $09                           ; sky colour set 0 (night) .. 7 (day)
wmode   = $0a                           ; what the windows do
wpos    = $0b                           ; next window in the ordered modes
ir      = $0c                           ; random generator state
irh     = $0d
ps      = $0e                           ; screen pointer
pc      = $10                           ; colour RAM pointer
pt      = $12                           ; text pointer
suny    = $14                           ; sprite y of the sun
it1     = $15
it2     = $16
mx      = $18                   ; x / 2 of the singers
mm      = $1c                   ; mouths, one behind the other
bow     = $20
hop     = $24
hour    = $25
bellt   = $26
pw      = $28                           ; window pointer in colour RAM
        .include "zp.inc"
        .include "build/map.inc"
        .include "sing.asm"
        .include "stage.asm"

; boot: interrupts off, ROMs out, copy graphics up, clear zp, start stinit.
boot    sei
        lda #$7f                        ; disable all CIA1 and CIA2 interrupts ...
        sta $dc0d
        sta $dd0d
        lda $dc0d                       ; ... and acknowledge pending ones
        lda $dd0d
        lda #0
        sta $d011                       ; screen off while copying
        sta $d015
        lda #$35                        ; $01 = $35: I/O visible, BASIC and KERNAL out (RAM at $e000 readable)
        sta $01
        ldx #0
; copy 2 KB characters to $c800 and 10 pages of sprites to $e000
-
        .for i in range(8)
        lda chars+i*256,x
        sta CHARS+i*256,x
        .endfor
        .for i in range(10)
        lda sprites+i*256,x
        sta SPR+i*256,x
        .endfor
        inx
        beq +
        jmp -
+       ldx #2                          ; clear zero page $02-$ff
        lda #0
-       sta 0,x
        inx
        bne -
        jsr stinit                      ; set up VIC, SID, FM, interrupt
        cli
        jmp *                           ; everything else happens in the interrupt
chars   .binary "build/chars.bin"
; cast.bin follows sprites.bin directly: together they are sprites $80 and up
sprites .binary "build/sprites.bin"
        .binary "build/cast.bin"
        .fill 256                       ; padding, the copy loop reads a full 10 pages
end
