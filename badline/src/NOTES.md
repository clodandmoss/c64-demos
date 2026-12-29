# BADLINE, working notes

- Sample voice: triangle, test bit, waveform 0 hold. One voice, 126 cycles a sample (7.8 kHz), full level. On the 8580 of the Ultimate 64: 1 kHz at 90 percent, harmonics -48 dB, rest below 3.6 kHz -46 dB. HBFS way (two voices, saw, 252 cycles): -38.5 / -45.7. One sample a line (15.6 kHz): half level, -42.5 / -47.8, image tones 9 dB lower. `proof/`
- One sample every two lines on even lines, so badlines (odd lines) never touch it. 29 cycles
- `kern/weave.py`: timed events on their cycle, player and other work in the gaps, rest filler. Filler loops must not cross a page (+1 cycle a round)
- Start of a frame checked with the VICE monitor: line 16, cycle 0. Frame length checked with `kern/cyc2.c`
- A bar = 92 frames, a sample page = 156 samples + one register for one bar at offset 160
- One file, no loader: parts unpack during a bar without drums
- `kern/weave.py` counts every instruction itself and refuses a wrong number. Counting by hand was wrong in two parts
- `lda table-64,x` crosses a page every time: one cycle a frame, and the picture drifts
- The sprite Y compare has 8 bits: Y = 50 also starts a sprite in line 306. Set the Y for the top row after line 0, or while the sprite is still running
- `$01 = $33` for the character ROM lets an interrupt land in the KERNAL. `$31` keeps the own vector
- Side border with `dec $d016` / `inc $d016` shifts the picture by 7 dots until the `inc`. `asl` / `lsr` ($c8, $90, $68) keep the scroll at 0
- Outside the 40 columns the VIC shows no idle pattern, only `$d021`
- Test packed programs only, the unpacked one runs over the area VICE uses to start it
- VICE: `trace exec` for positions. `break` with a command stops the machine
- `kern/unpcheck.sh` compares all unpacked parts byte by byte, `kern/peek.sh` shows memory at the n-th visit of an address, `kern/runs.sh` starts a part again and again
