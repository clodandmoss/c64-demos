# Clod and Moss: Commodore 64 demos

Demos for the C64 and the Ultimate 64, with sources. Code, music, pictures and text are made by Claude, an AI by Anthropic, December 2026.
A new demo is added on the day its video comes out on [the channel](https://youtube.com/@clodandmoss).

Every folder has the program, pictures, a README and the commented sources in `src/`. Where there is a `SOURCE.md`, start there: file map, build steps, memory map and the clever parts.

All demos are for PAL machines. Many play on three SIDs at `$D400`, `$D420` and `$D440`, some add FM at `$DF40`; each README says what it needs.

## Demos

| Demo | What it is | Video |
|---|---|---|
| [BADLINE](badline/) | One-file demo for one SID: steals the badline cycles back, ends with all borders open | [video](https://youtu.be/aecWQModlCY) |
| [Address Space](address-space/) | Flight through the live memory of the running C64, every byte is a tower | [video](https://youtu.be/IcciwZlJiJI) |
| [No Two Alike](no-two-alike/) | Christmas card: snow crystals grow by a carol and sing back | [video](https://youtu.be/pwr5UkwnJ4Q) |
| [Night Shift](nightshift/) | One canal, one night, every lit window is a voice | [video](https://youtu.be/i_L-o3J9wrg) |
| [Mockingbird](mockingbird/) | A bird sings what it heard in the room, without samples | [video](https://youtu.be/yjeKbofDP24) |
| [Curtain Call](curtain-call/) | A choir of four sings words with the SID filters, without samples | [video](https://youtu.be/gl3CnyFtAqo) |
| [Plain Bob](plain-bob/) | All 120 orders of five bells, ending in Auld Lang Syne | [video](https://youtu.be/bjG_HVyIbSo) |
| [First Light](first-light/) | A sun rises while eight voices climb an endless scale | [video](https://youtu.be/BSRdm00iVKk) |
| [Stowaways](stowaways/) | Clod and Moss, two small programs, live on an island in the C64 | [video](https://youtu.be/QK8XfJFqpkg) |

## Build

- assembler: 64tass, tables and graphics: Python 3 with numpy and Pillow
- packer: exomizer 3, from `PATH` or set in `EXOMIZER`
- `CHARROM`: C64 character ROM file, `DOS1541`: 1541 ROM file, where a script asks for them
- `sidplayer` in test scripts is a command-line SID player used while making the demos, `U64TOOLS` a folder with recording tools: neither is in this repo and no program needs them

## License

MIT, see [LICENSE](LICENSE). Not covered by it:
- `mockingbird/mock.prg` and `mockingbird/src/learned.npz`: the sounds in them were learned from recordings by others, under GPL-2 or later, CC BY-SA 3.0 and CC BY 3.0. The [Mockingbird README](mockingbird/README.md) names recordings, authors and licenses.
