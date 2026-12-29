; Zero page map shared by all parts. weave.py reads this file too: it must know which operands are
; zero page to count cycles (3 cycles instead of 4).
; $02 smp sample pointer (page = current sample page), $04-$17 ten stream pointers, $18-$1b player
; position, $1c-$1f sky/rip pointers (city), $21-$22 part control, $23-$33 unpacker, $34-$5f per part.
smp     = 2             ; samples of this frame, low byte 0
sng     = 4             ; ten streams of the song
pos     = 24            ; frame in the bar, 0 to 91
bar     = 25
nsmp    = 26
fib     = 27            ; frame in the beat, 0 to 22
sky     = 28
rip     = 30
ripn    = 32
left    = 33            ; not 0: the part is over
part    = 34
d11     = 35            ; $d011 at the start of a part
src     = 36
dst     = 38
cop     = 40
len     = 42
bits    = 44
off     = 45
cut     = 47
seg     = 49
d15     = 51            ; $d015 at the start of a part
t0      = 52            ; free for the parts, up to 95
PAGES   = $4000
PART    = $1400         ; code of a part: jmp init, jmp frame
