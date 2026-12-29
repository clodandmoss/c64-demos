# BADLINE: how the source works

One file demo for a PAL C64 with one SID (meant for 8580). Five parts: a fake BASIC screen that falls apart, a night
city with sprites in the borders, "63 cycles" (colour columns drawn by the CPU alone), "black ice" (a black on black
picture found with sprite collisions), and "out" (no borders, 104 sprites, no badline). 8 bit samples from one SID
voice play through everything. No loader: the next part unpacks during a bar without drums.

File names are relative to `src/`.

## File map

| File | What it does |
|---|---|
| `kern/mk.sh` | build |
| `kern/link.py` | assembles core and parts, packs, lays out memory, writes `all.prg` |
| `kern/core.asm` | resident code: start, music player, part change, unpacker, stable start of a frame |
| `kern/zp.inc`, `kern/macros.inc` | zero page map, `burn` (waste exactly N cycles) |
| `kern/weave.py` | the frame code generator (see below) |
| `kern/boot.asm` | part 0: typed BASIC screen, FLD |
| `kern/city.asm`, `city_frame.py`, `city.py`, `title.py` | part 1: code, frame generator, picture, sprites |
| `kern/steal.asm`, `steal_frame.py` | part 2: 63 cycles |
| `kern/ice.asm`, `ice_frame.py`, `ice.py` | part 3: black ice and its hidden picture |
| `kern/out.asm`, `out_frame.py`, `out.py` | part 4: out, and its sprite scenes. `out.asm` is hand written; the generated file is `build/out_frame.asm` |
| `kern/pack.c` | LZ cruncher |
| `kern/unp.c`, `unpcheck.sh` | test the 6502 unpacker in a simulator |
| `kern/cyc2.c` | test frame length in the simulator |
| `kern/vice.sh`, `peek.sh`, `t.sh`, `full.sh`, `runs.sh` | VICE and Ultimate 64 test runs |
| `music/music.py`, `music/tables.py` | the song (samples and register streams), player position tables |
| `proof/proof.asm`, `cyc.c`, `tone.py`, `sim6502.c` | the first experiment for the sample method, and the simulator |
| `NOTES.md` | working notes, with an explanation section |

## Build pipeline

`PARTS="steal_frame ice ice_frame out out_frame" EXO=<exomizer> kern/mk.sh` (this is what `full.sh` does; `mk.sh`
without `PARTS` only regenerates parts 0 and 1 and reuses what is already in `build/`).

1. `gcc` builds `pack`.
2. `music/music.py` writes `pages.bin`, `seq.bin`, `music.inc`; `music/tables.py` writes `tables.inc`.
3. `title.py`, `city.py`, `ice.py`, `out.py` draw the graphics; `city_frame.py`, `steal_frame.py`, `ice_frame.py`,
   `out_frame.py` generate the frame code (`build/*frame.asm`) and tables. `ice.py` and `out.py` need
   `build/chargen` (a copy of the C64 character ROM).
4. `link.py`: `64tass` for core (twice), boot and parts, `pack` for parts 2 to 4, writes `build/all.prg`.
5. Exomizer `sfx sys` makes `build/badline.prg`.

## How weaving works (`kern/weave.py`)

A PAL frame is 312 lines of 63 cycles: 19656 cycles. In parts 1 to 4 the whole frame is one straight piece of
generated code that jumps to its own start. There is no raster interrupt and no wait loop, so nothing resynchronises
it: every single instruction has to be counted.

1. The part's script says where the VIC stops the CPU: `badline(line)` (cycles 12 to 54) and `sprites(y, first, last)`
   (from cycle 55 + 2*first, 21 lines).
2. `at(line, cycle, code, n)` fixes code on an exact cycle. `cycles()` counts the instructions itself and refuses a
   wrong `n`.
3. `work(code)` is code that only has to happen once per frame (music player, game logic).
4. `emit()` sorts fixed events and stop windows on one timeline. Each gap gets as many work items as fit (in order),
   the rest is padded: `nop`, `bit $ea` (3 cycles) or the `burn` loop. Stop windows produce no code, because the CPU
   is frozen then anyway. The last 8 cycles are the jump back (or out to `partend`).
5. Too much code in a gap, a left over work item or a one cycle gap is an assert: the build fails instead of drifting.

The first frame is started on line 16, cycle 1, by `sync` in `core.asm`.

## Memory map

| Range | Content |
|---|---|
| $0002-$005f | zero page (`zp.inc`) |
| $0801-$13ff | core: player, unpacker, sync, seq table |
| $1400-$3fff | code of the running part (`jmp init / jmp frame`) |
| $4000-$7fff | sample pages; bytes 160-251 of a page hold one register stream for one bar |
| $8000-$a3ff | packed parts 2 to 4 |
| $a400-$bfff | boot (part 0); later `out.inc` of part 4 |
| $a800-$beff | sky and ripple tables (city) |
| $c000-$ffff | VIC bank 3 data of the running part |
| $d100-$dfff | overflow of packed part 4, RAM under I/O, copied to $8100 before unpacking |

## The cleverest parts

1. **Woven frames**: see above.
2. **Samples**: 29 cycles every second line, beside every effect. The DAC is loaded by letting a triangle oscillator
   run for a fixed time, then holding the level with the test bit and waveform 0.
3. **Side border opened with sprites on** (`out_frame.py`): sprite DMA stops only CPU reads. `asl $d016` puts its two
   write cycles exactly where the VIC tests the right border.
4. **Black ice**: the program never reads the picture. `$d01f` says whether the beam sprite covered a set pixel.
5. **Sprites three times**: the Y compare has only 8 bits, so row Y = 22 appears at raster 22 and at 278.
6. **Self timed music**: the player is straight code with a fixed cycle count, so it can sit in any gap of the frame.

## Known oddities

- `kern/steal_frame.py`, lines that fill the column heights: the stream pointers do not seem to match the column names.
  Stream k is read through `sng+2k`. The code reads `sng+2` (acid frequency low byte) for the "filter" column,
  `sng+16` (voice 3 attack/decay) for "pitch", and `sng+8` (filter cutoff) for "arp" and "hats", while the `arp`/`hat`
  tables test bits as if they got a voice control byte. The likely intent was `sng+8`, `sng+4` and `sng+14`. Found by
  reading the code, not checked on screen. The demo runs; four of the six columns may follow other registers than meant.
- `proof/proof.asm` needs `-D MODE=`, `-D SHOW=`, `-D WAVE=` and `-D TONE=` on the command line; no script here sets
  them.
