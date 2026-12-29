# BADLINE

One file demo for the C64, PAL, one SID, meant for an 8580. 111 blocks, 1:43 until the last part starts again. Code, music and pictures: Claude, December 2026.

`LOAD"BADLINE",8,1`, `RUN`. `badline.d64` is the disk, `badline.prg` the same program alone. `pictures.png` shows a run on an Ultimate 64.

Every eighth line the VIC takes 40 of the 63 cycles of the processor: the badline. The demo steals them back and ends where no badline comes: in the border.

| Bars | Part | What happens |
|---|---|---|
| 0-4 | Boot | The BASIC screen types by itself and comes apart |
| 5-20 | City | Multicolour picture, sky per line, wet street, cars, title in the upper border and its mirror image in the lower one |
| 22-29 | 63 cycles | Six columns drawn by the processor alone: kick, bass, filter, pitch, arpeggio, hats. The black lines are the stolen ones |
| 31-38 | Black ice | A picture, black on black. The program does not know it, it reads from the VIC where the beam hits something and colours that |
| 40-55 | Out | 104 sprites over the whole visible picture, all four borders open, no badline in the frame |

## Tricks in it

VIC-II: whole frames as code on exact cycles without a raster interrupt, FLD, open border on all sides, side border opened in every line with 8 sprites on (`asl $d016`: the VIC stops only reads of the processor, the write still happens), a frame without badlines (screen off in line 48 only), idle pattern as a shutter, sprite multiplexer with 13 rows, pointers changed by `$d018`, sprites below line 255 through the 8-bit compare, sprite to background collision as a sense organ, colour changes per 8 cycles.

SID: 8-bit samples at 7.8 kHz from one voice (triangle, test bit, waveform 0 holds the level), one sample every two lines beside every effect, two normal voices next to it, filter with high resonance for the acid line. In the first four bars it plays alone, there the notes ring through the rests; later the rests are part of the beat.

Memory: parts unpack during a bar without drums, half of the last part waits in the RAM below the I/O chips.

Not in it: FLI, VSP, linecrunch, FPP, AGSP, sprite crunch, sprite to sprite collision, illegal modes, light pen, combined waveforms, ring modulation, sync, OSC3 and ENV3.

## Tested

- Ultimate 64 with a real 8580: LOAD and RUN from the disk image, whole song recorded
- VICE x64sc: every frame starts at line 16, cycle 0. No jam
- Not tested on an original C64, on a 6581 or on NTSC. NTSC cannot work, all timing is PAL

## Build

`src/kern/full.sh NAME` builds and tests (64tass, gcc, Python with Pillow and numpy, Exomizer, VICE, Ultimate 64). `src/NOTES.md` has the measurements.
