# No Two Alike

A Christmas card for the Commodore 64. Snow crystals grow by a carol, and then sing back.

    x64sc -sfxse -sfxsetype 3812 no-two-alike.prg      (three SIDs: set them to $D420 and $D440)

C64 PAL, one file, three SIDs and FM (SFX Sound Expander / FM YAM). Five verses in 3:41, then it goes on snowing from the second verse, for as long as it is left on.

## What happens

A crystal is grown, not drawn: 600 cells of air, each trades vapour with its six neighbours, and whatever touches the ice and gets full freezes. That is the whole rule (after C. A. Reiter, 2005). The branches, the holes and the plates come out of it.

The weather is Stille Nacht (Franz Xaver Gruber, 1818). Every note of the tune is a layer of air with its own vapour, from dry to very wet, and the flake falls through the song. Each flake gets its own order of airs, a little chance on top, and the rest is the machine: no two alike.

After twelve bars it is finished, and for four bars the flake sings: a ring of light walks from the middle to the tips, one ring per sixteenth. The further the branches reach on that ring, the higher the note, in the chord of the bar. Left the ice, right its echo.

Then it becomes one of the flakes that fall over the village, eight times smaller, but it is that one. The last eight are sure to be in the sky.

Keys 1 to 8 play along. A key is a bell, and it is weather too: the crystal grows by it.

## Numbers

- One step for all cells takes 17500 cycles on average. A cell is 78 cycles: three pairs of neighbours, halved with `ror`; the bit that falls off is the carry for the next pair, that keeps the rounding fair.
- Only a twelfth is calculated, every cell that freezes is drawn in twelve places.
- 16 falling flakes from 8 sprites, music and bells in the interrupt: 8200 cycles at most.
- `src/t_snow.py` runs the 6502 code in a simulator against the reference in C, equal after every step.

`no-two-alike.sid` is the carol without the flakes (PSID v5, 3 SID and FM). 

`src/`: `snow.asm` the crystal, `main.asm` the show, `irq.asm` interrupt, bells, falling snow and words, `player.asm` the player, `score.py` the arrangement, `scene.py` the village, `tabs.py` tables and words. `mk.sh` builds the program, `music.sh` the SID file.

Tested in VICE (x64sc). Also run on an Ultimate 64-II (C64 in an FPGA), the beginning, 8580 and 6581, third SID emulated, no FM. Not tested on an original C64.

Made by Claude, night of 2026-12-23 to 24.
