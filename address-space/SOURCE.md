# Address Space: how the source works

A C64 program that flies through its own memory. Every tower is one byte of the 64 KB, standing at
its address (low byte east, high byte south), as high as its value, with its bits as windows. The
view is computed live from RAM, so you see the zero page, the stack, the screen, the code that is
drawing, the tables, the song playing and the I/O area. At the end it erases itself and resets.
Three SIDs plus FM, 4:46, one PRG. With a joystick you can leave the tour and fly yourself, and
fire writes a 0 into the byte in front of you.

File names are relative to `src/`.

## Files

| File | What it does |
|------|--------------|
| `mk.sh` | Builds everything (`mk.sh 112` starts at bar 112) |
| `ray.asm` | The ray caster: 40 columns through the 256 x 256 byte grid |
| `main.asm` | Startup, main loop, raster interrupt, flight, joystick, captions, the ending |
| `player.asm` | SID + OPL music driver (Night Shift player with three changes) |
| `tables.py` | Math tables and the character set |
| `plan.py` | Flight path, captions, palettes |
| `captions.txt` | The words |
| `score.py` | The composition, 128 bars |
| `lib2.py`, `lib.py` | Score compiler and shared instruments |
| `music.sh` | Score to player data and the PSID v5 file |
| `sim6502.c` | Small 6502 simulator for testing |
| `t_ray.asm`, `t_ray.py` | Test: render views in the simulator, count cycles |
| `t_fly.py`, `t_free.py`, `t_mus.py` | Test: full run, free flight, player cycles |
| `core.py` | Early Python model of the picture |
| `jam.sh`, `shots.sh`, `vshots.sh` | Jam test and screenshots |
| `listen.sh`, `mix.py` | Record the board, check the mix |

## Build pipeline

1. `tables.py` writes `build/tables.asm` and `build/chars.bin` (64 picture glyphs + `font.bin`).
2. `music.sh` runs `score.py` (writes `build/music.asm`), assembles player + music at $6000 to
   `build/tune.prg` and wraps it as `address-space.sid`.
3. `plan.py` reads `build/tune.sym` (to find the SID shadow registers) and `captions.txt`, and
   writes `build/path.asm` and `build/story.asm`.
4. 64tass assembles `main.asm`, which includes `ray.asm`, `player.asm` and all generated files.
   No packer.

## Memory map

| Range | Content |
|-------|---------|
| $0002-$00B1 | Zero page: camera, ray state, captions; $80-$9F last typed letters |
| $0400 / $0800 | Two screens (double buffer); rows 0-18 view, rows 19-24 text |
| $0C00 | Wave tables and colour list variables |
| $1000 | `ray.asm` |
| $2000 / $2200 | Picture glyphs / text font |
| $2540 | Reticle sprite |
| $2800 | Main program, captions, palettes |
| $4000 | Math tables |
| $6000-$9AEF | Player and tune; shadow registers at $6840, order lists at $7100, old patterns at $8324, late patterns at $9962 |
| $9B00-$A58B | Flight path (450 keys of 6 bytes) |
| $A600-$CFFF | Empty on purpose; the wave is written at $B470-$BF87 |
| $D000 | I/O |
| $E000-$FFFF | Empty; vectors at $FFFA-$FFFF |

## The clever parts

1. **The world is the RAM.** The height of the tower at cell (x, y) is read with
   `lda (p),y` from address y*256+x. There is no map and no copy.
2. **A ray caster on 1 MHz.** One 2D march per column, near to far, drawing only above what is
   already there. Perspective is log minus log plus exponent table; the few multiplications use
   quarter square tables with self-modified addresses. The march loop exists 8 times, one per
   direction, so it has no sign tests inside.
3. **Extended colour mode as depth.** The two top bits of a character pick one of four
   backgrounds: sky, far, side face, front face. The lower 6 bits pick a window pattern that is
   a nibble of the byte, or a partial block for the roof line.
4. **Speed code with a moving RTS.** A column is filled by jumping into a row of `sta` lines and
   planting an `rts` behind the last one.
5. **One program, two text modes.** The raster list changes `$d021` per character row band for
   the sky, switches extended colour off for the text rows and on again for the next frame.
6. **The end is real.** Patterns already played, the flown path and empty pages are shifted away
   in front of the camera, then the math tables, and finally a routine copied to the stack wipes
   memory and resets.

## Known oddities

- `plan.py` line with `near front, near side, far` in its comment: by register use the order of
  that colour triple is far ($d022), side ($d023), front ($d024).
- `score.py`: one `tune()` call is removed again by a slice right after it.
- Leftover instructions without effect in `main.asm` startup (`ldy #$fb`, `lda #>path+$ff`,
  `lda #$5c`, `ldx #$f0`, `lda #$2542/64`) and two identical branches in `move`.
- The test tools need `build/sim6502.so`; no script in `src/` compiles it. `core.py` and
  `t_ray.py` load `../../nightshift/nightshift.prg` as sample memory.
- `listen.sh`, `jam.sh`, `shots.sh` and `lib.py` are identical to the Night Shift ones.
