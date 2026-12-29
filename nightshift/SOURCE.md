# Night Shift: how the source works

One canal at night, 23:00 to 08:00, C64 PAL, about 5 minutes. A multicolour picture of houses in
which every lit window is a voice of the music: 9 SID voices on three SIDs ($D400, $D420, $D440)
and 9 FM voices on an OPL chip at $DF40/$DF50. When a part stops, its window goes dark. A clock
tower strikes the hours, the sky dissolves through the night, and there is snow, smoke, stars, an
aurora, a cat, a bread bike and two gulls.

File names are relative to `src/`.

## Files

| File | What it does |
|------|--------------|
| `mk.sh` | Builds everything: `build/nightshift.sid` and `build/nightshift.prg` |
| `music.sh` | Score to player data, assembles it at $1000, writes the PSID v5 file |
| `score.py` | The composition: 166 bars of waltz, one 16 bar block per hour |
| `lib2.py` | Score compiler for 18 tracks (SID + FM): patterns, tables, filter programs |
| `lib.py` | Older compiler; only its note names, wavetables and instruments are used |
| `player.asm` | SID + OPL music driver |
| `main.asm` | The picture show: raster interrupts, story clock, windows, effects, sprites |
| `gfx.py` | Draws the picture as pixel pairs plus window/wall/sky maps |
| `data.py` | Turns the picture and the story plan into assembler tables and binaries |
| `levels.py` | Loudness per hour of a recording |
| `listen.sh` | Plays on the board and records line-in |
| `jam.sh` | Many VICE starts with random timing, counts CPU jams |
| `shots.sh` | Screenshots from the player's emulated C64 |
| `vice.sh` | One screenshot from VICE |

## Build pipeline

1. `music.sh` runs `score.py`, which uses `lib2.py` to write `build/music.asm` (tune data) and
   `build/lights.asm` (which voice plays in which bar).
2. `music.sh` writes `build/tune.asm` (constants + `player.asm` + `music.asm`), 64tass makes
   `build/tune.prg`, and a Python snippet puts a PSID v5 header around it (`nightshift.sid`).
3. `gfx.py` draws the preview; `data.py` (which imports `gfx.py`) writes `build/data.asm`,
   `build/data2.asm`, `build/bitmap.bin`, `build/sprites.bin`.
4. `mk.sh` extracts the addresses of the player's `bar`, `row`, `trig`, `frame` into
   `build/tune.inc` so the picture can follow the music.
5. 64tass assembles `main.asm` into `build/nightshift.prg` (one file, no packer).

## Memory map

| Range | Content |
|-------|---------|
| $0002-$0033 | Zero page of the picture code |
| $00FB-$00FE | Zero page of the player |
| $0801 | BASIC line `SYS 18944` |
| $1000-$4956 | Player and tune data |
| $4A00-$9CCF | Picture code, tables, variables (`codeend` = $9CD0) |
| $A000-$BF3F | Bitmap as loaded (copied to $E000 at start) |
| $C000-$C3FF | Screen RAM (VIC bank 3), sprite pointers at $C3F8 |
| $C400 | Sprites; slot 0 is the clock hands, built at run time |
| after sprites, below $D000 | Sky colour sets (`data2.asm`) |
| $D800 | Colour RAM |
| $E000-$FF3F | Bitmap shown; vectors at $FFFA/$FFFE are RAM |

## The clever parts

1. **The picture is drawn once.** Each element type uses its own colour source: sky = `$d021`,
   glass = screen high nibble, wall = screen low nibble, trim = colour RAM. Switching a window
   is a handful of byte writes (a precomputed address list per window, plus its reflection).
2. **Per line sky and water.** irq1 changes `$d021` on every line of the sky; irq2 does the same
   for the water and also changes `$d016` per line, which makes the reflection ripple. Sunrise
   is a change of the colour table, one line per few frames in shuffled order.
3. **The music drives the light.** The player exposes a "new note" flag and the bar number. A note
   flashes its window; the per bar table from the score decides which windows stay lit.
4. **Player spreads its load.** SID tracks on frame 0, FM tracks in three groups on frames 1-3,
   next bar prepared on frame 4. SID registers come from a shadow copy written first thing, so
   write timing does not depend on how much work the frame has.
5. **Cheap aurora.** A dither pattern is written into the sky bitmap once; after that only one
   colour byte per cell changes, five columns per frame, with the edge made of three sines.
6. **Snow, smoke, stars and text are EOR drawn**, so drawing again removes them without a backup
   of the picture, and snow stops at the roof line from a per column height table.

## Known oddities

1. **FIXED 2026-12-25: the code now starts at $4A00 (`SYS 18944`) and a `.cerror` guards the
   tune end. The original text follows.** **The music overlapped the code in `nightshift.prg`.** The tune is $1000-$4956, but the picture
   code starts at `* = $4800` and 64tass lets it overwrite the tail. 341 bytes of pattern data
   differ between `build/tune.prg` and the same range in the PRG. The affected patterns are
   p600-p639, used by FM track 15 (celesta/marimba, many bars from 97 to 162) and by tracks 16
   and 17 (**the tower bell, including the 23:00 strikes at bars 4-10**). `nightshift.sid` is not
   affected. The shipped PRG and `release/programs/nightshift.prg` are identical to the build, so
   both have it. Not checked by ear. A fix would be moving `* = $4800` above the tune end.
2. **Hour hand starts 24 dial minutes fast.** `hourh` starts at 55 (the 11 o'clock position);
   22:45 would be 53. Found by reading the code, not checked on screen.
3. `clock`: `cpx #0 / beq _h` branches to the next instruction (no effect).
4. `main.asm` says the shooting star lasts 90 frames; the code stops it at 80.
5. Leftovers: the first `T2` in `score.py` is overwritten; `fills` is unused; a condition in
   `arp()` is always true; `gfx.py` has loops that do nothing, an unused `drift`, an uncalled
   `lamp()`, and its docstring names a `build/gfx.asm` that is not written; `data.py` has a
   "baker" comment with no code under it.
