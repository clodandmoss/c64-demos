; burn N: waste exactly N cycles (24 or more) with little code: some nops, a 5 cycle dex/bne loop,
; and 'bit $ea' (3 cycles) when the rest is odd.
burn    .macro          ; burn \1 cycles, 24 or more, X lost. The loop never crosses a page
; where would the loop start? if its branch would cross a page, pad with nops first (m bytes)
low     = (* + 2) & $ff
m       = low >= $fd ? $100 - low : 0
n       = \1 - 2*m - 1
; loop = 5k+1 cycles with ldx, r = what is left for single instructions (never 1)
k       = (n - (n % 5 == 1 ? 6 : 0)) / 5
r       = n - k*5
        .rept m
        nop
        .endrept
        ldx #k
-       dex
        bne -
        .if r & 1
        bit $ea
        .rept (r-3)/2
        nop
        .endrept
        .else
        .rept r/2
        nop
        .endrept
        .endif
        .endm
