# STOWAWAYS: how the source works

Two small creatures (Clod and Moss) live on a 40x21 island on a PAL C64. Each has five needs, a memory of what it has
seen, a private vocabulary, songs, and its own neural net (163 inputs, 24 hidden, 1 output, 16 bit weights) that says
how good an idea is and keeps learning while it lives. The starting weights come from a longer running PC simulation
(`terrarium/`), frozen in `minds.json`. Sound: 3 SIDs plus the FM chip of an SFX Sound Expander.

File names are relative to `src/`.

## File map

| File | What it does |
|---|---|
| `mk.sh` | builds `build/stowaways.prg` |
| `export.py` | minds.json to C64 data: weights, rules, map, colours, compressed sentences, `data.h` |
| `tiles.py` | pixel art from the web page to 8x8 characters and sprites |
| `nettab.py` | quarter square multiply tables, tanh, derivative, random table |
| `notes.py` | SID/FM note tables, speech table, sound effect table |
| `main.c` | world, needs, seeing, choosing, learning bookkeeping, talking, screen (cc65) |
| `net.s` | the neural net: forward pass and learning in 6502 |
| `sys.s` | start, raster interrupt, sprites, water, keys, path search, read under I/O |
| `sound.s` | songs, speech, sea, rain, effects, FM bell and hum (included by sys.s) |
| `bins.s` | font and weight blobs into their segments |
| `c64.cfg` | ld65 memory layout |
| `pack.c` | own LZ cruncher |
| `unpack.asm` | BASIC stub and depacker (64tass) |
| `sim6502.c`, `sim.py` | 6502 test bench that runs the real .prg and draws the screen |
| `t_day.py`, `t_keys.py`, `t_learn.py`, `t_life.py`, `t_mood.py`, `t_net.py` | tests |
| `jam.sh`, `vshots.sh`, `listen.sh` | VICE jam test, VICE screenshots, record the real board |
| `terrarium/world.py` | PC world: map, things, growth, rules |
| `terrarium/life.py` | PC creatures: needs, deciding, moving, doing, posting |
| `terrarium/brain.py` | PC nets (the value net is the one that moved) |
| `terrarium/words.py`, `art.py`, `voices.py` | invented words, song/drawing taste, hand written sentences |
| `terrarium/server.py`, `tide.py`, `web/index.html` | PC web view and outside link (only the art in index.html is used by the C64 build) |

## Build pipeline (`mk.sh`)

1. `export.py minds.json` writes `build/data.s`, `build/data.h`, `build/w0.bin`, `build/w1.bin`.
2. `nettab.py` writes `build/nettab.s`; `notes.py` writes `build/notes.inc` and `build/fire.inc`.
3. `cc65 -Or -Cl main.c` gives `build/main.s`; `ca65` assembles everything; `ld65 -C c64.cfg` gives `build/image.bin`
   (a flat memory image from $0801 to $fec1) and the label file.
4. `pack.c` crunches the image (63169 to 38889 bytes).
5. `64tass unpack.asm` puts BASIC stub, depacker and packed data together: `build/stowaways.prg` (39195 bytes).

## Memory map (run time, `$01 = $35`)

| Range | Content |
|---|---|
| $0002-$007b | zero page |
| $0200-$03ff | path search queue |
| $0400 | screen (depacker code runs here first) |
| $0801-$1fff | start code, rodata |
| $2000 / $2200 / $2800 | ECM characters / sprites / text font |
| $2b00-$b0ff | tables, code, data, bss |
| $b100-$cfff | weights of Moss (7874 bytes) |
| $d000-$dfff | compressed sentences in RAM under the I/O chips |
| $e000-$fec1 | weights of Clod |
| $fec2-$fff7 | cc65 C stack |

## The cleverest parts

1. **Multiply without multiply** (`net.s` factor/prod): quarter square tables, with the factor stored in the low byte
   of zero page pointers. `lda (s1l),y / sbc (s2l),y` then is one 8x8 product.
2. **Sparse input**: apart from 9 senses, only 4 inputs are on and they are 1. So the forward pass is adding rows of
   weights. The part that is equal for all ideas of one decision is computed once (`net_base`).
3. **Stochastic rounding** (`net_learn`): a weight step smaller than one unit is added to a random byte and only the
   carry reaches the weight. Small lessons still count on average.
4. **Thinking does not stop the world** (`main.c`): one or two ideas are scored per main loop round; the world ticks
   every 8 video frames. Gumbel noise added to the scores turns "take the maximum" into softmax sampling.
5. **Extended colour mode** as free tile backgrounds: top two bits of a screen code select grass, sand, water or white.
   Water and fire animate by changing the character set, not the screen.
6. **Everything under the chips**: sentences (byte pair compressed) live under $d000, one net at $e000; the depacker
   unpacks with `$01 = $34` and moves the packed data out of the way first.

## Known oddities

- FIXED 2026-12-25 (`sta $d428`; the video recorded before has no rain sound). `sound.s`: the rain voice (SID 2 voice 2) never got a frequency: nothing writes $d427/$d428 after the initial
  clear, so the noise generator stands still and rain is probably silent. Not verified by ear.
- `t_net.py` needs `ztest.s`, `test.cfg` and `build/sim6502.so`, which are not there. It cannot run as is.
