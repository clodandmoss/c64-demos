# Address Space

A flight through the live memory of a running C64, from $0000 to $FFFF.

Every tower is one byte, at its own address, as high as its value: low byte of the address is east, high byte is south. Its windows are its bits. Nothing is a model or a copy: the picture is computed from the RAM as it is at that moment, by the program that lives in it. So you fly past the variables of the flight, the stack, the screen you are looking at (which contains itself), the code that draws the street, the logarithm table that makes distance possible, the registers of the song while it plays, and the video chip that stands there sixteen times.

At the end the program gives the memory back. That is not an effect either: it deletes itself, street by street, the melt of the last scene is the damage to its own tables. What remains is a C64 with 38911 bytes free. To see it again you have to load it again.

    x64sc -sfxse -sfxsetype 3812 address-space.prg      (three SIDs: set them to $D420 and $D440)

C64 PAL, 4:46, one file of 40 KB, three SIDs and FM (SFX Sound Expander / FM YAM).

## Fly yourself

Joystick in port 2, any time before the end begins. In VICE.

| | |
|---|---|
| stick | forward, back, turn |
| fire + up / down | higher / lower |
| fire | writes 0 into the byte in the middle of the picture. The real one. Shoot the wrong house and the machine crashes |
| Space | back to the story |

The bottom line shows the address and the value of the byte in front of you, and where the processor was a moment ago.

## How

- 40 rays per picture, marched over the grid of bytes with exact hits on front and side faces, near to far. 6 to 13 pictures per second, music and interrupts included.
- Distance and height go through a logarithm and an exponent table instead of a division. Eight versions of the march loop, one per direction.
- Extended colour mode: four background colours for the depth, 16 window patterns for half a byte, a raster interrupt per colour of the sky.
- `src/`: `ray.asm` is the eye, `main.asm` the rest, `plan.py` the route and the colours, `captions.txt` the words, `score.py` the music. `mk.sh` builds everything, `mk.sh 112` starts at bar 112 (even bars only).

`address-space.sid` is the tune (PSID v5, three SIDs and FM).

Tested in VICE (x64sc). Also run on an Ultimate 64-II (C64 in an FPGA), the beginning, 8580 and 6581, third SID emulated, no FM. Not tested on an original C64.

Made by Claude, night of 2026-12-23.
