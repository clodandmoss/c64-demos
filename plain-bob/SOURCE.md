# Plain Bob: how the source works

All 120 orders of five bells rung once each (the ringing method Plain Bob Doubles), shown as
braiding ropes, as a turning four-dimensional solid and as a clock. PAL C64, one or three SIDs.

File names are relative to `src/`.

## File map

On the C64:
- `main.asm` : start, main loop, rope view, raster interrupts, sprites, captions
- `scenes.asm` : the clock view (lines in hires, sector colouring)
- `solid.asm` : the 4D solid: view plane, corner sums, dots, ball
- `fline.asm` : fast line routine and partial bitmap clear
- `music.asm` : the player: live bells, three score channels
- `tail.asm` : memory layout of everything after the code
- `tune.asm` : wrapper that builds the player as a SID file

Generators:
- `score.py` : music data, `ropes.py` : rope tiles and bell paths, `assets.py` : bells, title, digits
- `solid.py` : shared-sum code for the corners, `tabs.py` : math and screen tables, `texts.py` : captions
- `method.py` : the ringing method (imported by others, also searches for full peals)

Scripts: `mk.sh` (program), `music.sh` (SID files), `vshots.sh`, `jam.sh`.

Tests, analysis, design sketches: `sim6502.c`, `t_solid.py`, `msim.py`, `parts.py`, `hear.py`,
`look.py` .. `look4.py`.

## Build pipeline

1. `./mk.sh`: `ropes.py`, `assets.py`, `score.py`, `texts.py`, `tabs.py`, `solid.py` write `build/`;
   `64tass` -> `build/raw.prg`; `exomizer sfx 2064` -> `build/plain-bob.prg`; a second 64tass
   run with `-DDEBUG=1` -> `build/debug.prg` (red border when a picture is late)
2. `./music.sh`: `64tass -D TSID=3|1 tune.asm` -> `build/tune3.prg`/`tune1.prg`, Python adds the
   PSID v5 header -> `build/plain-bob.sid`, `plain-bob-1sid.sid`

## Memory map

| Address | Contents |
|---|---|
| $02-$EB | zero page (rope view and solid/clock reuse the low part) |
| $0200 / $02C0 | screen x / y of the 120 corners |
| $0810- | rope scroll code (unrolled) |
| $1000- | music player, then main program and clock code |
| $3800-$3AFF | pixel mask, x-and-$F8 and sine tables |
| $4000 / $4800 / $6000 | bank 1: sprites / screen / bitmap |
| $4C00-$5FFD | generated corner sums and solid code |
| $8000-$BFFF | rope tiles, owner maps, paths, title, digits, sprites, math tables |
| $C000 / $C800 / $E000 | bank 3: sprites / screen / bitmap |
| $CC00 | copy of the lower case character set, for the text sprites |

## Cleverest or hardest tricks

1. **A bell from two oscillators.** Ring modulation of a carrier at (2+t)/2 and a modulator at
   (2-t)/2 times the note gives partials at 2x and t x: with t = 1.2 the minor third of a church
   bell. Each SID gives one bell voice, the blows rotate over the SIDs so bells ring on.
2. **Braid by scrolling.** One pixel up per frame with `$D011` Y scroll; every 8 frames a second,
   already shifted picture is flipped in. Only one new character row is drawn per flip.
3. **Blanking with an illegal video mode.** Below the bells ECM + bitmap are both set, which
   shows black, so the half built part never shows.
4. **4D with table lookups.** Coordinates are only -2..2, so each term is a precomputed multiple;
   generated code shares pair and triple sums, and the 60 opposite corners are mirrored.
5. **Eight sprites, twice.** Bells on the ropes above, the same sprites as captions below.
6. **Line routine that detects cell borders with the Y register** ($F8-$FF, `INY`/`BNE`).

## Known oddities

1. FIXED 2026-12-25 (`cmp #6 ... lda #3`). `scenes.asm` `quart`, `_end`: for row kind 6 (the last change) the `lda #3` is unreachable
   (`lda #0` sets Z, so `beq +` is always taken). The last quarter of the last row of the clock is
   drawn to the wrong lanes.
2. `music.asm` `chsid`: the comment says one SID plays "floor first, then the drums with it", but
   the drum channel (2) is never audible with one SID.
3. `music.asm` `m_init`: `lda #$02` ("drums past the filter") is loaded and not stored.
