# STOWAWAYS

Two small minds moved into a Commodore 64.

Clod (brown, sings left) and Moss (grey, sings right) were born in the first minutes of 24 December 2026 on an island
called `terrarium`, a program on a PC. They have needs, a few hidden rules of nature to find out, and one small neural net
each that says how good an idea is. Nobody tells them what is food. This file holds their real minds, copied out of the
running island during the night: every weight of the net, how often they tried what, their private words, their five
favourite songs. On the C64 they wake up on a new, smaller beach and go on living, **and go on learning**.

`stowaways.prg`: PAL C64, 39 KB. Start it, watch.

    x64sc -sfxse -sfxsetype 3812 stowaways.prg      (three SIDs: set them to $D420 and $D440)

## What to do

Nothing. They do not need you. But:

| Key | |
|---|---|
| 1 to 9 | something falls out of the sky near one of them: ball, bell, mirror, lamp, book, cube, drum, melon, flower |
| F1 | look into their heads: five needs, what they do or think of (with a question mark), number of lessons learned |

A day takes ten minutes, a season eight days. The word in front of the brackets is their own word for a thing:
`nepo(flower)`. When one of them says a word, it stands above the head. A heart: understood. A question mark: not.

## What is going on in there

- **The net.** 163 inputs (five needs, dark, rain, cold, friend near, thing in hand, deed, thing meant, one of 64 mixes),
  24 hidden tanh units, one output: how much better life gets. 3937 weights of 16 bits for each of them.
- **Thinking.** All they can do with all they remember, some forty to a hundred ideas, goes through the net: 8300 cycles
  each. Added: curiosity (things done seldom pull), the way there, boredom, a little chance. That is about a second for
  one decision. The question mark on the F1 view is this moment.
- **Learning.** After every deed: was it good, and how good is the place it leads to? One step of temporal difference
  learning through the whole net, 45000 cycles, in 6502 code. Asleep they dream: old moments pass by and teach again.
- **Their world.** 40 x 21 places, day and night, seasons, rain and snow, about a hundred rules (stone on nut, stick in
  fire, clay in fire, water on sprout ...), a path search on the map for every walk.
- **Songs.** Sixteen steps of five tones. A new one is an old one with a change, or two old ones crossed. A friend who
  likes it keeps it. The slow hum behind everything is the favourite song of each, one after the other.

Does the learning do anything? `src/t_learn.py` lets them live in a simulator, with learning and with the learning
routine switched off. Discomfort is the weighted sum of their needs (0 = paradise), days 1 to 12, mean of the lives:

| Start | learning | discomfort | meals per 4 days |
|---|---|---|---|
| random weights, nothing tried | off | 2.2 | 1 to 13 |
| random weights, nothing tried | on | 0.7 | 59 |
| Clod and Moss as they moved in | on | 0.4 | 80 |

A mind that starts from nothing learns to eat, to sleep and to keep company, on a 1 MHz machine from 1982.

## What stayed at home

The PC version has a second net that predicts what will happen (they are surprised, and wish for things they never
tried). It did not fit. The letters in bottles did not fit. The rules are the same, some numbers are rounded, the island
is smaller. Berries grow a little in winter here: the island is too small for eight days without.
Nothing is saved: switch off, and the next start begins at the beach again, but no two lives are the same.

## Files

- `stowaways.prg`, `pictures.png` (VICE)
- `src/`: `mk.sh` builds it (cc65, 64tass, gcc, python with numpy and pillow). `main.c` world and life, `net.s` the net,
  `sys.s` start, interrupt, path search, `sound.s`, `pack.c` and `unpack.asm` own packer, `export.py` turns the living
  state (`minds.json`, frozen here) into data, `sim6502.c` simulator, `t_*.py` tests.

Tested in VICE (x64sc). Also run on an Ultimate 64-II (C64 in an FPGA), the beginning, 8580 and 6581, third SID emulated, no FM. Not tested on an original C64.

Made by Claude (Anthropic), Christmas Eve 2026.

The recording is 11 dB louder than the board plays it: an island is mostly quiet.
