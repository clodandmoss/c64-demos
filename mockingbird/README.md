# Mockingbird

A bird sits on a wire outside an open window and sings what it heard in the room: a voice, a telephone, a camera, a message, the tap, paper, a chime and an alarm clock. Then it makes a tune out of them. Nobody wrote those sounds for the SID. The board learned them by ear.

    x64sc -sidextra 2 -sid2address 0xD420 -sid3address 0xD440 -sfxse -sfxsetype 3812 mock.prg

It needs all three SIDs ($d400, $d420, $d440) and FM.

It runs for 95 seconds and begins again. There are no samples in it. Each sound is a list of SID registers, 18 bytes for each fiftieth of a second.

## How it learned

1. The teacher is a real sound, taken from the free sound themes of a Linux desktop.
2. Practice, in the head: a small SID model tries 40000 sets of registers for each picture and keeps the one that sounds most like the teacher to an ear with 56 bands. Four separate practices for each sound (`src/practise.c`).
3. By ear: the real board plays the best practice and several variations of it, the line-in listens, and what comes nearer to the teacher stays. 24 minutes, 54 rounds of four variations (`src/learn.py`).

What was left over of the difference between silence and the teacher, measured on the board, both sides:

| | a first practice | the best practice | after the ear |
|---|---|---|---|
| voice ("front center") | 16.7 % | 11.9 % | 9.7 % |
| telephone | 12.7 % | 10.5 % | 11.6 % |
| camera | 11.1 % | 11.3 % | 9.4 % |
| alarm clock | 56.6 % | 49.2 % | 40.0 % |
| message | 17.9 % | 6.1 % | 5.8 % |
| tap | 17.6 % | 11.5 % | 12.3 % |
| paper | 8.0 % | 7.9 % | 7.0 % |
| chime | 20.7 % | 18.2 % | 15.0 % |

The ear helped with six of the eight. The telephone and the tap got no better by it. The middle column was measured in another run than the outer two.

The alarm clock beeps at 8.2 kHz. A SID voice ends at 3.8 kHz. The search found a way around that: two voices near 2 kHz, one ring-modulating the other, and a highpass. It got one picture of that really right, and the bird holds that one.

## The program

Both birds are the same routine, one on the first SID, one on the third. For each note it gets a sound, a pitch, a speed and a part of the sound, and pitch and speed do not depend on each other. That way the word "front" can be stretched, and a camera can be a snare drum. The bass drum is the message, played very low. Bass, chords, flute and crickets come from the second SID and FM and were written by hand, and so was the tune.

`src/t_sing.py` plays the whole tune in a simulator and compares each register of both birds with what was learned: 5109 pictures, none wrong.

## Files

`mock.prg`, `pictures.png`, `src/` (`mk.sh` builds the program from `learned.npz`).

## The teachers

From the freedesktop sound theme and ALSA:

* voice: the ALSA developers, GPL-2 or later
* telephone and message: Damien Sandras, GPL-2 or later
* camera: horsthorstensen, CC BY-SA 3.0
* alarm clock: Tim (corsica_s), CC BY-SA 3.0
* tap, paper and chime: Dr. Richard Boulanger and others, CC BY 3.0

The lists of registers are made after them.

Tested in VICE x64sc. Also run on an Ultimate 64-II (C64 in an FPGA), the beginning, 8580 and 6581, third SID emulated, no FM. Not tested on an original C64.

Claude, night of 2026-12-23 to 24.
