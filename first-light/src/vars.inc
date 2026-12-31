; vars.inc - zero page variables of the sound (from $a0), shared by main.asm and
; tune.asm. t_time.py reads this file to find the variables by name.

FADE = $500                             ; frames of the fade phase, $500
z = $a0
t = z                                   ; frame counter, 16 bit
rise = z+2                              ; ladder position, 24 bit
p = z+5                                 ; pointer
q = z+7                                 ; ladder step of the current voice
tmp = z+9                               ; scratch, 7 bytes
where = z+16                            ; step of each of the 8 voices: low at +0..7, high at +8..15
seed = z+32                             ; random generator
bwait = z+33                            ; frames until the next chirp
bcnt = z+34                             ; frames left in this chirp
bleft = z+35                            ; repeats left of this word
word = z+36                             ; current bird word 0-7
bf = z+37                               ; bird frequency, 16 bit
head = z+39                             ; write position of the delay line
fon = z+40                              ; last FM bird value (is it keyed on)
cut = z+41                              ; filter opening
fmwait = z+42                           ; frames until the next bell
bell = z+43                             ; bell channel in turn, 0-2
bvoice = z+44                           ; ladder voice of each bell
bnew = z+47                             ; bell must be struck again
over = z+50                             ; piece finished
bsil = z+52                             ; bell not yet struck
lasta = z+55                            ; last fnum written per bell
lastb = z+58                            ; last block byte written per bell
zend = z+61
