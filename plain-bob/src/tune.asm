; Wrapper that turns music.asm into a SID file (music.sh): $1000 = init, $1003 = play,
; TSID = number of SIDs (1 or 3).

zp = $fb
* = $1000
        jmp t_init
        jmp m_play
        .byte 0
t_init  lda #TSID
        jmp m_init
        .include "music.asm"
