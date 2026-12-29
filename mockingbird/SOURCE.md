# Mockingbird: how the source works

A bird sits on a wire and sings what it heard in the room: voice, telephone, camera, message, tap, paper,
chime, alarm clock. The sounds are not samples: each is a list of SID register values, 18 bytes per frame,
learned on a PC by search and then tuned "by ear" through the real board and line-in. About 95 seconds, loops.

File names are relative to `src/`.

## Files

| File | What it does |
|---|---|
| `main.asm` | the program: two "singers", SID 2 + FM stream, picture, captions |
| `play.asm` | picture player used while learning |
| `teachers.py` `cut.py` | load and cut the teacher sounds |
| `practise.c` | stage 1: search with a SID model |
| `ear.py` | the board as a function: play, record, measure |
| `learn.py` | stage 2: tune on the real board |
| `scores.py` `pairs.py` `look.py` | report card, listening pairs, spectrograms |
| `song.py` | the 95 second script: notes, accompaniment, captions |
| `scene.py` `art.py` | background and sprites |
| `sim6502.c` `sim.py` `t_sing.py` | simulator and test |
| `mk.sh` | build |

## Pipeline

Learning (done once, not part of `mk.sh`):
1. `cut.py` -> `build/NAME.f32` (teachers)
2. compile `practise.c`; `practise NAME tries seed` -> `build/NAME-seed.reg`
3. `learn.py minutes` (needs the board, `play.asm`, `ear.py`) -> `build/best.npz`
4. `learned.npz` holds the result (no script in `src/` writes it)

Build (`mk.sh`):
1. `art.py` -> `build/spr.bin`
2. `scene.py` -> `build/scene.bin`, `sky.inc`, `stars.inc`
3. `song.py` (reads `learned.npz`) -> `build/song.asm`, `song2.asm`
4. `64tass -C main.asm` -> `mock.prg`

## Memory map

| Address | Content |
|---|---|
| $0801- | code, event lists, captions, FM init, tables, 1000 cell "kinds", font |
| $5400 | sprites |
| $5c00 | screen (bitmap colours), pointers at $5ff8 |
| $6000 | bitmap |
| $8000- | SID 2 / FM stream and sound pictures |
| zp $02-$22, $30-$4f, $50-$55 | general, two singers, multiply and main |

## The hardest parts

1. **Learning.** `practise.c` evolves 18 register bytes per 1/50 s until a band loudness measure matches.
   `learn.py` then does paired comparisons on the real chips: candidates and the current best in the same take.
2. **Pitch and speed apart.** A sound is a table; the pitch is a 16x8 multiply on each frequency (`times`),
   the speed a fixed point step through the table.
3. **Envelope from sustain.** AD = 0, loudness is the sustain nibble; to make a voice louder the gate is
   dropped for one write, because the SID cannot raise sustain on a running envelope.
4. **Sky changes without tearing the main job.** One character row per main loop turn, colours looked up per
   cell "kind".

## Known oddities

- `song.py`: the filler record for waits over 250 frames writes register 8 = 0 into the SID 2 range
  (`$d428`, voice 2 frequency high). One such record is in the current `build/song2.asm`.
- `learned.npz` has no generating script in `src/`.
