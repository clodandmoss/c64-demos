# First Light: how the source works

A PAL C64 piece of 2 minutes 38 seconds for three SIDs and FM: a sun that rises
over a sea while eight SID voices climb an endless (Shepard) scale. There are no
characters and no bitmap. The picture is one colour per raster line plus eight
sprites.

File names are relative to `src/`.

## File map

| File | What it does |
|---|---|
| `main.asm` | The picture: stable raster, 200 line colour loop, sky, sea, sun |
| `sound.asm` | Three SIDs and FM: the endless rise, bells, two birds, the ending |
| `vars.inc` | Zero page variables of the sound |
| `tune.asm` | Wrapper that turns the sound into a .sid file |
| `gen.py` | Computes all tables and the sun sprites |
| `mk.sh` | Build: PRG and SID |
| `sim6502.c`, `see.py` | Small 6502 simulator for the PC and its Python wrapper |
| `t_time.py` | Measures the worst case work per frame in the simulator |

## Build pipeline (`mk.sh`)

1. `gen.py` -> `build/ladder.bin`, `speed.bin`, `size.inc`, `look.inc`, `sun.bin`
2. `build/wait.inc` is created with one `nop` if it does not exist
3. 64tass `main.asm` -> `build/first-light.prg`
4. 64tass `tune.asm` -> `build/tune.prg`
5. Inline Python: PSID v5 header + tune + song length -> `build/first-light.sid`

For testing (by hand): compile `sim6502.c` to `build/sim6502.so`, then `python3 t_time.py`.

## Memory map

| Range | Use |
|---|---|
| `$a0-$dc` | zero page of the sound |
| `$e0-$e6` | zero page of the picture |
| `$07f8` | sprite pointers |
| `$0801` | BASIC stub `SYS 2061`, jump to start |
| `$1000-$3aff` | sound code, speed table, 9 KB ladder tables |
| `$3c00-$3dff` | sun sprites |
| `$3fff` | VIC idle byte, 0 |
| `$4000-` | `sky`, `sun`, `st` line tables, `look.inc`, code |
| `$df40/$df50` | FM address / data |

## The cleverest tricks

1. **The rise that never arrives.** Eight voices in fifths and octaves move up together. Loudness is the pulse width, shaped as a bell curve over the ladder, so a voice can jump from top to bottom while silent.
2. **A screen without characters.** Display enable is off while line 48 passes, so there are no badlines and the CPU has every cycle. It is switched on again in time to open the border.
3. **The 63/52 cycle loop.** Each line writes two colours. A branch whose offset is written from a table skips 11 cycles of padding on lines where four sprites steal them. No compare, no jitter.
4. **Stable raster by polling.** Three times in a row the code reads `$d012` right at a line edge and adds cycles if the line has not changed yet.
5. **The sun is painted by colour.** All sprites use the shared colour `$d025`. A line written in the sky colour is a gap. Moving the gap pattern makes the stripes sink; a ripple table makes the reflection.
6. **Dimming by moving a pointer.** To make night, the sky loop reads the colour ramp `dim` bytes too low, where 256 zero bytes (black) lie.

## Known oddities

- `sound.asm` says "2.4 times the high byte is the FM number"; the code computes 2.5 times.
- `t_time.py` says the beam gives 111 lines; its own formula is 102 lines.
