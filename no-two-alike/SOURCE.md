# No Two Alike: how the source works

A C64 Christmas card: a snow crystal is grown by a cellular automaton while "Stille Nacht" plays, the carol
decides the "weather" per note (so every flake differs), the finished flake sings a song read from its own
shape, then shrinks to a sprite and falls over a village. Three SIDs plus OPL FM, 3:41, then it loops.

File names are relative to `src/`.

## Files

| File | What it does |
|---|---|
| `main.asm` | top file: boot, show loop (grow, sing, shrink, take off, melt), drawing |
| `irq.asm` | raster interrupt: sprite multiplex, music call, bells, keys, captions |
| `snow.asm` | the crystal automaton in 6502 |
| `player.asm` | 9 SID voices + 9 FM voices player |
| `score.py` | the arrangement, writes `build/music.asm` plus live tables |
| `lib2.py` | score compiler for that player |
| `lib.py` | older compiler; here only its note names, wavetables and instruments are used |
| `tabs.py` | lookup tables, captions, flake sprites |
| `scene.py` | the village picture |
| `ref.c` | the automaton in C (reference for tests) |
| `flakes.py` | host preview of flake shapes |
| `sim6502.c`, `sim.py` | 6502 simulator and harness for the whole program |
| `t_snow.py` `t_song.py` `t_keys.py` `t_see.py` `t_mus.py` | tests |
| `mix.py` | level check of a recording |
| `mk.sh` `music.sh` | build the prg / the PSID v5 file |
| `vshots.sh` `jam.sh` `listen.sh` | VICE screenshots, crash hunting, line-in recording |

## Build pipeline (`mk.sh`)

1. `scene.py` -> `build/scene.bin`, `hex.inc`, `win.inc`, `scene.png`
2. `score.py` (imports `lib2.py`, which imports `lib.py`) -> `build/music.asm`
3. `tabs.py` -> `build/tabs.asm`, `dots.bin`, `scene_b.bin`, `scene_c.bin`
4. `64tass -a -C main.asm` (includes `irq.asm`, `player.asm`, `snow.asm` and the generated files) -> `no-two-alike.prg`

`music.sh`: `score.py`, then assembles only player + music at $6000 and writes a PSID v5 header
(3 SIDs, FM flag, song length appended). 

## Memory map

| Address | Content |
|---|---|
| $0400 / $07f8 | colour matrix / sprite pointers |
| $0801-$0bff | BASIC stub, boot, random generator |
| $0c00-$0fff | 16 flake sprites (pointers $30-$3f) |
| $1000-$1fff | show code, font |
| $2000-$3f7e | bitmap, sprite work buffer |
| $4000- | irq, player, music data, snow code, tables |
| $a000-$bbff | U, T, SL, SH (7 pages each) |
| $bc00-$c4ff | gamma tables, freeze queue, histogram, song, colour ages |
| $ca00- | pixel counts per cell |
| zp $20-$38 / $40-$69 / $70-$95 / $fb-$fe | automaton / main / irq / player |

## The hardest parts

1. **The automaton in 8 bit.** Six neighbours are added as three pairs, each halved with `ror`; the bit that
   drops out goes into the next addition through the carry. The division by 12 uses three /6 tables with
   different rounding offsets so truncation does not bias the growth. Rows are unrolled so all accesses are
   absolute,X.
2. **1/12 of a flake.** Only cells with 0 <= r <= q are computed; ghost cells left of each row make the
   mirrors free. Drawing puts each frozen cell in all twelve places.
3. **Two tasks, one CPU.** The interrupt owns the music position (`phase`, `vrow`) and a tick counter; the
   main loop does the slow work and catches up late ticks.
4. **16 flakes from 8 sprites.** Each sprite is used twice, 128 lines apart, switched at lines 90, 180, 251.
5. **The song of the flake.** For every ring the code finds how far the branches reach sideways; that becomes
   a note of the current chord (`mksong`), played by the irq and lit by `light` on the same row.
6. **Shrinking.** Lit pixels per character cell are counted, a histogram finds the threshold that keeps about
   110 cells, and one character becomes one sprite pixel.
