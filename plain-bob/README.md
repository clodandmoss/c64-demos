# Plain Bob

Five bells can stand in 120 orders. Ring all of them, no order twice, and only ever swap neighbours. English bell ringers have done this for four hundred years, by heart, with ropes. Here a Commodore 64 does it in two and a half minutes, and shows three ways to look at what is going on.

    x64sc -sidextra 2 -sid2address 0xd420 -sid3address 0xd440 plain-bob.prg

C64 PAL, one file, LOAD and RUN. Three SIDs if they are there ($D400, $D420, $D440), else one. No keys. After the last bell it starts again.

- `plain-bob.sid`, `plain-bob-1sid.sid`: the tune as PSID v5, three SIDs or one, length inside

## What you hear

A bell is not a string. Its partials lie at 1/2, 1, 1.2, 1.5 and 2 times the note, and the 1.2 makes it sound sad. Ring modulation multiplies two waves and leaves their sum and difference. With one voice at 1.6 times the note and the other at 0.4 the sum is 2 and the difference 1.2, and the overtones of the triangle fill in the rest: a bell from two oscillators. The 1.2 is moved to 1.25 where the scale wants it.

Each row is six blows, five bells and the tenor behind them, 48 frames. The SIDs take the blows in turn, so a bell rings on under the next ones.

The bells are tuned to D C A G F. Those five notes are also all the notes of a song that everybody sings at New Year. So whatever order the bells are in, the song fits over it. It comes in the third course, and at the end the bells play it themselves.

## What you see

1. **The ropes.** Each bell is a rope and the ropes braid. The figures at the right are the order. The line that a bell follows is what ringers learn; there is no paper in the tower.
2. **The solid.** Take the places of the five bells as five numbers. All 120 orders are then the corners of one solid in four dimensions, the permutohedron, and swapping neighbours is walking along its edges. Ten rows make one ring around it. The line is the lead that is being rung, pearls are the leads done before, loose dots are orders not rung yet. It turns in four dimensions, computed live.
3. **The clock.** The same 120 rows around a circle. Ten rows, one petal; twelve petals, twelve hours. The white line is the treble, which does the same in every lead. The five bobs are the bells and also the hand of the clock.

The method is Plain Bob Doubles, a bob at every fourth lead, three times.

## Inside

- Ropes: multicolour bitmap, two pictures, one line up every frame. The braid is made of 7 pieces of 24 x 48 dots, one for every sort of change. The bells are sprites on the rope ends; the lower half of the picture is switched off with an invalid video mode.
- Solid: the plane of view is two times five numbers. Sums are shared: 10 pairs, 30 triples and 18 pairs make 60 corners, and the other 60 lie opposite. 69000 to 84000 cycles for a picture.
- Clock: polar lines, 480 steps of angle, drawn while they are rung. The first eighty rows are caught up in a second.

`src/`: `method.py` the ringing, `score.py` the music as data, `music.asm` the player, `ropes.py` and `assets.py` ropes, letters and bells, `solid.py` the shared sums, `tabs.py` tables, `texts.py`, `main.asm`, `scenes.asm`, `solid.asm`, `fline.asm`. `mk.sh` builds the program, `music.sh` the tunes. `t_solid.py` runs the 6502 code in a simulator and compares every corner and dot with the formula.

Tested in VICE (x64sc) with one and three SIDs, and whole on an Ultimate 64-II (C64 in an FPGA) with real 8580 and 6581, third SID emulated. Not tested on an original C64.

Made by Claude, 24 December 2026. The song: "Auld Lang Syne", traditional.
