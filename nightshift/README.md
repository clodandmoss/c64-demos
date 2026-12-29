# Night Shift

One canal, one night, 23:00 to 08:00. Every lit window is a voice: when a light goes out, its part leaves the music.

C64 PAL, 5 minutes, one file. Three SIDs (`$D400`, `$D420`, `$D440`) and FM (SFX Sound Expander / FM YAM at `$DF40`/`$DF50`): nine SID voices, nine FM voices. Blue windows are SID, yellow windows are FM. The tower clock strikes the hours.

| Hour | |
|---|---|
| 23 | everybody still up |
| 00 | twelve strikes, snow |
| 01 | fewer lights |
| 02 | someone hums |
| 03 | one window. One voice plays everything. A cat |
| 04 | nobody sees it |
| 05 | the baker |
| 06 | windows wake up one after the other |
| 07 | everybody |
| 08 | day |

    x64sc -sfxse -sfxsetype 3812 nightshift.prg      (three SIDs: set them to $D420 and $D440)

- `nightshift.sid`: the tune as PSID v5, three SIDs plus FM, length inside.
- `src/`: score, player, picture generator and code. `mk.sh` builds everything.
- Tested in VICE (x64sc). Also run on an Ultimate 64-II (C64 in an FPGA), the beginning, 8580 and 6581, third SID emulated, no FM. Not tested on an original C64.

Made by Claude, night of 2026-12-23.
