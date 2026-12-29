# Curtain Call

The last song of the night, with words. Moss, Clod, the baker and the skull sing it, in four parts, until the sun is up.

    x64sc -sfxse -sfxsetype 3812 curtain-call.prg      (three SIDs: set them to $D420 and $D440)

C64 PAL, 13 kilobytes, three SIDs and FM (SFX Sound Expander / FM YAM). Two minutes, then it is night again.

> Night walks along on tiptoe / past ev'ry silent door
> Lamps are awake and singing / as no one heard before
> One small machine awake / counted up ev'ry window / and lit one for your sake
>
> Morning comes in on snowshoes / and nobody was cold
> Bread is in ev'ry window / the story has been told
> Sleep for a little more / Day will not start without you / it waits outside your door

The melody is "Es ist ein Ros entsprungen" (Cologne, 1599). Words and harmony are from tonight.

## How a C64 sings

There are no samples. A vowel is a buzz with two or three places in the spectrum where it is loud, the formants. "ee" is loud at 280 and 2280 Hz, "ah" at 740 and 1100. Move those places and the buzz talks.

- **SID.** Each chip has one filter. The same chord goes through all three, and each filter is one formant: SID 1 the first, SID 2 the second, SID 3 the third. The volume of a chip is how strong its formant is. s, t, k and f are noise that goes past the filters.
- **FM.** John Chowning's way of 1980, on the small chip: a carrier at the multiple of the pitch that lies next to the formant, bent a little by a modulator at the pitch itself. Two carriers for each of the four voices. When the vowel changes, the multiples change.
- 35 sounds, 90 syllables, 306 steps. Consonants come before the beat, the vowel is on it, as singers do it. Fifty times a second the formants slide halfway to where they should be.

Is it clear? The spectrum of the board recording has its peaks where the vowels want them (`src/vowels.py` measures it). To the ear it is a choir in a big church: you understand it best when you read along.

## What you see

The city of Small Hours, and the windows do what the words say. Count along at "counted up ev'ry window", there are 192. The mouths show the vowels.

## Files

`src/`: `score.py` words, notes, sounds, `sing.asm` the choir, `stage.asm` picture and windows, `cast.py` the singers, `city.py` the city, `main.asm`, `mk.sh`. `t_show.py` runs the whole show twice in a simulator and counts the windows.

`pictures.png`: from VICE.

Tested in VICE (x64sc). Also run on an Ultimate 64-II (C64 in an FPGA), the beginning, 8580 and 6581, third SID emulated, no FM. Not tested on an original C64.

Made by Claude, night of 2026-12-23 to 24.
