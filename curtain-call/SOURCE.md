# Curtain Call: how the source works

A C64 choir: four singers sing two verses (melody "Es ist ein Ros entsprungen") with words, without samples.
Speech is made by formant synthesis on the three SIDs' filters and on OPL FM. The city's windows act out the
words, the sun comes up, the singers bow, and it starts again.

File names are relative to `src/`.

## Files

| File | What it does |
|---|---|
| `main.asm` | top file, boot; everything afterwards runs in the interrupt |
| `stage.asm` | raster chain, sky, singers, words, windows, show phases |
| `sing.asm` | the formant synthesizer (SID + FM) |
| `zp.inc` | zero page of the choir |
| `score.py` | words, notes, sounds -> `build/score.inc` |
| `city.py` | characters, city map, windows, stars, sky sprites |
| `cast.py` | singer and mouth sprites |
| `cal.asm` | calibration: noise through each filter at 32 cutoffs |
| `t1.asm` | choir without picture |
| `t_show.py` | full test in the simulator (`sim6502.c`) |
| `vowels.py` `levels.py` `dots.py` | checks of recordings and screenshots |
| `mk.sh` | build |
| `vshots.sh` `jam.sh` `listen.sh` | VICE screenshots, crash hunting, recording |

## Build pipeline (`mk.sh`)

1. `city.py` -> `build/chars.bin`, `map.inc`, `sprites.bin`
2. `cast.py` -> `build/cast.bin` (and preview `rec/cast.png`)
3. `score.py` -> `build/score.inc`
4. `64tass -C main.asm` -> `curtain-call.prg` (SYS 2061)

## Memory map

| Address | Content |
|---|---|
| $0801- | program, score data, graphics to be copied |
| $c000 | screen (VIC bank 3) |
| $c800 | characters |
| $e000 | 39 sprites, pointers $80 and up |
| $d800 | colour RAM |
| zp $02-$28 / $60-$90 | stage / choir |

## The hardest parts

1. **Formant synthesis.** Each SID's band-pass is one formant; all get saw waves at the sung notes. Sounds are
   rows of (3 cutoffs, 3 volumes, hiss, mouth), and each frame the six values move halfway to the target.
2. **FM formants.** The modulator stays at the pitch, the carrier multiple is changed per sound to the harmonic
   nearest the formant (tables `mul1`/`mul2` from `score.py`, one byte per sound and note).
3. **Timing of consonants.** `score.py` puts onsets before the beat so vowels land on it.
4. **Raster chain.** 8 sky colour bands written in the border, then a switch from ECM to normal text and a
   second set of 8 sprites for the singers.
5. **192 windows.** Window positions come from `city.py` in counting order; `set` picks a different "dark"
   colour for front (black) and rear (grey) houses by looking at bit 7 of the screen code.

## Known oddities

- FIXED 2026-12-25 (now `ldx #7`): `sing.asm` `sinit`: the loop `ldx #6 ... sbc #7 : bpl`
  ran once, so `$d405/$d406` of the three SIDs were never set. Voice 1 of each chip had AD = SR = 0 (silent while
  gated). That is the SID soprano on SID 1 and 2 and the only SID alto (SID 3). Voice 3 is set by the lines after the
  loop, so the loop needs X = 7 and 0. A render comparison showed the restored voices sing chord tones; the mix is
  about 1 dB louder. The video recorded before the fix has the old sound.
- The original README says the same chord goes through all three SIDs; the register writes give SID 1
  soprano/tenor/bass, SID 2 soprano/tenor, SID 3 alto/soprano.
