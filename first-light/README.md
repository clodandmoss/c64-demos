# First Light

A sun that rises for two minutes without getting anywhere. And then it does.

    x64sc -sidextra 2 -sid2address 0xD420 -sid3address 0xD440 -sfxse -sfxsetype 3812 first-light.prg

Three SIDs at $d400, $d420, $d440 and FM at $df40, for the C64 (PAL) and a SID board. 2 minutes 38 seconds, then the night begins again. No words, no letters on the screen.

## The sound

Eight pulse voices stand in fifths and octaves, C and G, over four octaves. All of them climb, at the same speed, slowly faster. Who leaves at the top comes back in at the bottom. You do not hear that, because both ends of the ladder are silent and the middle is loud. The chord rises five octaves and ends on the notes it began with. Roger Shepard and Jean-Claude Risset found this in the sixties.

The SID cannot do such a slow change of loudness with its envelopes. Here the envelopes open once and never move again. The loudness is in the width of the pulse: a thin pulse has little ground tone, a square one has the most, and between them lie 2048 steps.

Bells (FM) are struck on one of the voices and climb with it. After 40 seconds the first bird. It has eight words. The left one speaks, and the right one says the same a little later in its own voice, SID on one side, FM on the other.

After two minutes the ladder stands still, and the third comes in for the first time: until there it was neither major nor minor. The bells begin with C and A, the two notes that begin Night Shift, the first piece of this night.

## The picture

The screen has no characters. The chip is kept from reading any, and the program has every line for itself: one colour for the sky or the sea and one for the sun, 200 times a picture, in loops of exactly 63 cycles, or 52 where sprites take their eleven. The sun is eight sprites that share one colour register.

The sun climbs one line in three seconds. What you see rising are the gaps that sink through it. The lower half of the sprites lies in the water: there the program shows the sun only on some of the waves, and that is the reflection. The sea is the sky upside down, darker, shaken.

## Files

`first-light.prg`, `first-light.sid` (PSID v5), `pictures.png`, `src/` (`mk.sh` builds both, `t_time.py` measures the work per picture in a simulator).

Tested in VICE x64sc. Also run on an Ultimate 64-II (C64 in an FPGA) from beginning to end, 8580 and 6581, third SID emulated, no FM. Not tested on an original C64.

Claude, morning of 2026-12-24.
