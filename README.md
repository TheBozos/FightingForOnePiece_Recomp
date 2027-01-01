<img src="docs/branding/ffop_banner.png" alt="Fighting for One Piece, native PC port by The Bozos" width="100%">

<div align="center">

# FightingForOnePiece_Recomp

**A native PC port (Windows, Linux) of *Fighting for One Piece* (NTSC-J, `SLPS-25545`), made by statically recompiling the game's PlayStation 2 code to C++.**<br>
Not an emulator: the game's own MIPS R5900 code, rebuilt as a native program, with Sony's libraries answered natively.

![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-1b8cff)
![Compiler](https://img.shields.io/badge/compiler-GCC%20%7C%20Clang-1b8cff)
![Based on](https://img.shields.io/badge/based%20on-BozoEngine-17a35b)
![Status](https://img.shields.io/badge/status-playable-17a35b)

<img src="docs/screenshots/gum_gum_pistol.jpg" width="49%" alt="Luffy lands a two-hit combo on Sanji aboard the ship"> <img src="docs/screenshots/vs_smoker.jpg" width="49%" alt="Luffy faces Smoker at the start of a round">
<img src="docs/screenshots/title_screen.jpg" width="49%" alt="Fighting for One Piece title screen"> <img src="docs/screenshots/character_select.jpg" width="49%" alt="Luffy and Zoro on the character selection screen">
<img src="docs/screenshots/fight.jpg" width="49%" alt="Luffy punches Zoro in Training Mode"> <img src="docs/screenshots/special_move.jpg" width="49%" alt="Zoro surrounded by red hit effects in Training Mode">

<sub>Fighting for One Piece on BozoEngine. The bottom row shows Training Mode.</sub>

</div>

> [!IMPORTANT]
> No game files are included: no ELF, IRX modules, data archives, or code generated from them.
> You need **your own copy** of the Japanese release, PS2 ID **`SLPS-25545`**. The port is built against that disc's executable:
>
> | File | SHA-1 |
> |---|---|
> | `SLPS_255.45` | `e445f2af578e3780bcd7f59cf57c57b491f3c747` |

## For players

You build the game yourself, on your PC, from **your own disc**: nothing of the game is in the download. The
[releases](https://github.com/TheBozos/FightingForOnePiece_Recomp/releases/latest) have a Windows zip and a Linux
archive. You need a disc image of the Japanese release, `SLPS-25545` (`.iso`, or `.bin` with its `.cue`), the game's
only one.

**Windows.** `FightingForOnePiece_Recomp-<version>.zip` holds `FFOP Launcher.exe`, our code with BozoEngine's, and the
build kit (compiler, CMake, Ninja, a static FFmpeg for the movies, Python). Unzip it outside `Program Files` with about
5 GB free, start the launcher, pick your disc image, click **Prepare the game** (once: it recompiles the game's code
and its sound modules, then compiles `ffop`), then **Play**. Requires Windows 10 1903 or newer, a 64-bit CPU and
OpenGL 3.3.

**Linux.** `FightingForOnePiece_Recomp-<version>-linux.tar.gz` holds `ffop-launcher`, the same code and the SDL3 and
Dear ImGui sources; the compiler, Python and FFmpeg are your system's. The build needs GCC, CMake 3.21+, Ninja,
pkg-config, Python 3 and the development files of FFmpeg (`libavcodec`, `libavutil`), X11 (with its extensions) or
Wayland, OpenGL and PipeWire, PulseAudio or ALSA; **Prepare the game** names the packages to install for Debian,
Ubuntu, Fedora, Arch and openSUSE when one is missing. Extract it anywhere with about 5 GB free and run
`FightingForOnePiece_Recomp/ffop-launcher`; the disc picker uses your desktop's file dialog (xdg-desktop-portal) or
zenity.

The launcher checks your disc (the boot ELF's SHA-1), runs `scripts/ffop_build.py` with its progress on screen, and
starts the game. Stopping a build is safe: **Prepare the game** continues from there. At start it asks GitHub for the
latest release (the setting turns that off); **Update** downloads it, checks its SHA-256, installs it over the release
folder and restarts, and the next **Play** rebuilds only what changed. Its settings tab writes the game's `video.ini`
(window mode, size, texture upscaling); in the game, F2 opens the settings window. Saves, settings and logs live in
`%APPDATA%\FightingForOnePiece_Recomp` on Windows and `~/.local/share/fightingforonepiece_recomp` on Linux
(`PS2X_USER_DIR` moves them). The launcher speaks English and French.

The launcher builds on its own, with SDL3 and Dear ImGui fetched by CMake:

```bash
cmake -S launcher -B build/launcher -G Ninja -DLAUNCHER_VERSION=0.0.0-test -DLAUNCHER_COMMIT=$(git rev-parse HEAD)
cmake --build build/launcher        # build/launcher/ffop-launcher (FFOP Launcher.exe on Windows)
build/launcher/ffop-launcher --version
```

`--self-check <file> [--report <path>]` checks a release folder without opening a window: its parts, the changelog's
section for the version, and the disc check of `<file>` (any file that is not a disc is refused through the build
script). `--release <dir>` points the launcher at another release folder.

From a clone instead:

```bash
git clone https://github.com/TheBozos/FightingForOnePiece_Recomp.git
cd FightingForOnePiece_Recomp
python3 scripts/ffop_build.py --disc "/path/to/Fighting for One Piece (Japan).iso" --out ~/ffop-build
~/ffop-build/FFOP/play_ffop.sh
```

`ffop_build.py` checks the disc (the boot ELF's SHA-1), extracts what the build reads (`SLPS_255.45` and the nine sound
modules in `MODULES/`), builds BozoEngine's recompiler, generates the code, compiles `ffop` and stages a game folder:
`ffop`, the ELF, `ffop_symbols.txt`, `disc.iso` (the movies and the game's data are read from it) and `play_ffop.sh`
(`Play FFOP.cmd` on Windows). Each step is skipped when its inputs did not change; `--check` only checks a disc.

**RecompLauncher.** Releases carry a [`recomplauncher.json`](recomplauncher.json), so
[RecompLauncher](https://recomplauncher.com) can install FightingForOnePiece_Recomp, check your disc, prepare the game
with the same build, show the video settings (display mode, frame rate, render scale, texture upscaling) and back up the
memory cards. A game set up there keeps its saves, settings and logs in its own `recompdata` folder: copy `mc0` and
`mc1` across to bring saves from the launcher.

| Key | |
|---|---|
| F2 | Settings: controls, video, cheats |
| F3 | Frame rate overlay |
| F11, Alt+Enter | Full screen |

A controller is used when one is connected, otherwise the keyboard; both are rebound in the settings window and kept
in `input.ini`.

**Cheats** (all off by default, never saved): the Cheats tab (F2) switches them during a fight, and these variables
turn them on at launch (`ffop-headless` too). **The computer's fighters do nothing** (`FFOP_NO_AI=1`): a fighter the
computer plays gets no buttons, so it stands without attacking or guarding. **Infinite health** and **One-hit KO** are
by side, 1P and 2P (`FFOP_INFINITE_HEALTH` and `FFOP_ONE_HIT_KO`: `1`, `2` or `12`, any other value but `0` both):
infinite health means the hits take nothing from the bar; with one-hit KO the first hit empties it.
`FFOP_CHEATS_LOG=1` logs each hit's damage and the health left (`[ffop:cheats]`).

### Saves, settings and logs

| | Linux | Windows |
|---|---|---|
| User folder | `$XDG_DATA_HOME/fightingforonepiece_recomp` (`~/.local/share/fightingforonepiece_recomp`) | `%APPDATA%\FightingForOnePiece_Recomp` |

It holds the memory cards (`mc0/`, `mc1/`), `input.ini`, `video.ini` and the logs.

## Status

**Playable on BozoEngine, in a window.** The first port ran on PS2Recomp ([RECOMP_NOTES.md](RECOMP_NOTES.md)). On
BozoEngine there is no emulation: no GS, VIF or VU1 model, only native code.
The game boots, plays the logo and opening movies, and draws the title, the menus, character select, the VS screen and
the fights (stage, fighters with their ink outlines, hit effects, HUD) natively, with music, sound effects and voices.
Fighting Mode, VS Fight (against the CPU or a second pad), Training and Option run on the eight stages, with the pause
menu, the Continue screen, the results and the memory card's saves and loads. Gamble (the bet, five fights, the payout
and the ending), Recording (a fight against the CPU or a second pad, saved to the card) and Replay (that fight loaded
and played back) run too. The headless runs are checked by rendering their draw lists in software.

| Milestone | |
|---|:---:|
| Build on BozoEngine, with a symbol map for the stripped ELF | ✅ |
| Boot: kernel, CD reads, sound modules (native IRX), memory card, pads | ✅ |
| Logos and movies (`MOVIES/*.PSS`): native libmpeg, sound | ✅ |
| 2D: title, menus, character select, VS screen, HUD | ✅ |
| VU0 microprograms in C++ | ✅ |
| 3D: rigid and skinned meshes, outlines (VU1 programs by hand) | ✅ |
| Music, sound effects, voices | ✅ |
| Text library: the memory card messages | ✅ |
| Modes: Fighting, VS Fight, Training, Option; pause menu, Continue, results, memory card | ✅ |
| Modes: Gamble, Recording, Replay; the ending | ✅ |
| The game in a window (`-DFFOP_WINDOW=ON`), held to 60 frames a second | ✅ |
| Releases: the launcher, the build kit, Windows and Linux downloads | ✅ |

✅ works

The frame-buffer effects the code holds (the afterimage at 0x19AC78, the radial blur at 0x19AF00, the fades at 0x19B610,
0x19BC40 and 0x19C190) have no caller in the ELF and run in none of the modes; nothing reads the frame buffer back.

A recording keeps the pads, not the random generator, which the game never seeds: Recording's character select draws one
number that Replay's path does not, so a replay against the CPU can part from the recorded fight. A fight between two
pads replays hit for hit.

## How it works

```
disc ELF ──► bozo-recomp (recomp/ffop_symbols.txt) ──► C++ in the build tree
disc IRX ──► BozoEngine tools/native_irx ───────────► C++ in the build tree
                                                            │
   BozoEngine: native kernel · native Sony libraries ───────┼─► ffop-headless
   runtime/:   FFOP's overrides, frame boundary, sound modules ┘
```

- The ELF is stripped. We used BozoEngine's [symbol matcher](https://github.com/TheBozos/BozoEngine/blob/v0.7.47/tools/symbolmap/bozo_symbolmap.py)
  to identify Sony library functions in [the symbol map](recomp/ffop_symbols.txt). [The reviewed list](recomp/ffop_reviewed.txt)
  contains the names we verified by reading the code.
- `bozo-recomp` turns the game's code into C++. BozoEngine answers the named library functions natively.
- The disc's sound modules (LIBSD, SDRDRV, MODHSYN, MODMSIN, STRADPCM, SKSOUND, SKHSYNTH, SKMSIN, SKSADPCM) are
  translated at build time and run on BozoEngine's compiled-library host.
- `runtime/` holds what is specific to the game:
  - the frame boundary at the main loop's frame wait (the sync-V callback at the vblank);
  - the DMA driver, readbacks, display registers and timers (the movie player's T0 pacing, the frame meter's T3)
    answered natively;
  - the movies on the renderer's backdrop;
  - the 2D sprite system (textures decoded from EE memory through one GS page's addressing, TEST's alpha test with
    its fail mode), and the text library's glyphs (the memory card messages);
  - the VU0 microprograms in C++;
  - the 3D draw lists, rigid and skinned meshes with the VU1 programs' arithmetic written by hand, textures from the
    bank uploads;
  - the sound modules' wiring.

The engine is a [BozoEngine release](https://github.com/TheBozos/BozoEngine/releases): `cmake/bozo_engine.json` pins its
version and SHA-256, and configuring fetches it into `BozoEngine/` (or `cmake -P cmake/bozo_engine_fetch.cmake` alone).
To move to another release, change both in that file. To build on a local engine checkout, pass
`-DBOZO_ENGINE_DIR=<checkout>`. Fixes made for this port that are not specific to the game go to
[TheBozos/BozoEngine](https://github.com/TheBozos/BozoEngine).

## Requirements

- Linux (developed on Arch) or Windows (MSYS2 UCRT64's GCC)
- CMake 3.21+, Ninja, GCC or Clang with C++20, and Python 3
- On Linux, install the [development libraries listed above](#for-players). Only the manual extraction script needs `bsdtar` from libarchive.
- On Windows, GCC only: Clang's `__builtin_longjmp` on Win64 breaks the engine's stops (`cmake/mingw-cross.cmake`)
- Your own copy of `SLPS-25545` as a disc image (the extracted ELF is checked against the hash above)

## Build and run

One command turns your disc into a game folder: it checks the disc, reads the files the build needs, recompiles and
compiles the game, and stages it with the disc image.

```bash
git clone https://github.com/TheBozos/FightingForOnePiece_Recomp.git
cd FightingForOnePiece_Recomp
python3 scripts/ffop_build.py --disc "/path/to/Fighting for One Piece (Japan).iso" --out ~/ffop
~/ffop/FFOP/play_ffop.sh
```

`--game <dir>` stages the game somewhere else than `<out>/FFOP`, `--check` only checks the disc, and `--redo <step>`
runs a step again (`--help` lists the rest). Each step prints a `PROGRESS`, `SKIP`, `DONE` or `ERROR` line for a launcher;
the tools' output goes to `<out>/logs/`. A step an earlier run finished with the same inputs is skipped. On Linux the
build first names the packages it lacks. `python3 -m unittest discover -s tests` runs the build and update scripts'
tests (no game data needed).

By hand:

```bash
scripts/extract_iso.sh "/path/to/Fighting for One Piece (Japan).iso"   # disc files -> game/
cmake -S . -B build/bozo -G Ninja -DFFOP_ELF="$PWD/game/SLPS_255.45"
cmake --build build/bozo --target ffop-headless
build/bozo/ffop-headless --iso "/path/to/Fighting for One Piece (Japan).iso" --frames 3000 --print
```

For the window, configure with `-DFFOP_WINDOW=ON` and build the `ffop` target. On Windows, `-DFFOP_GUI_SUBSYSTEM=ON`
builds it without a console window; a cross build from Linux takes `--toolchain cmake/mingw-cross.cmake` and
`-DFFOP_HOST_TOOLS=<folder with this machine's bozo-externals and bozo-recomp>`. It takes `--iso`, `--pad-script` and
`--capture-dir` / `--capture-frames`.

The run prints what the game logs and why it stopped. `--wav file` writes the mixer's output, `--profile` adds the library calls by name and the device
accesses by site; `--pad-script` takes a frame-keyed pad script. The sound modules are read from `MODULES/` next to
the ELF (`-DFFOP_IRX_DIR` names another folder). `scripts/dis.sh` disassembles the ELF between two addresses, and the
`scripts/irx*` helpers do the same for the IOP modules.

## Disc facts

| | |
|---|---|
| Boot ELF | `SLPS_255.45`, entry `0x10001C`, stripped |
| Video mode | NTSC (`SYSTEM.CNF` `VER = 1.01`) |
| IOP modules | `MODULES/*.IRX`: CDVDSTM, LIBSD, MCMAN, MCSERV, MODHSYN, MODMSIN, PADMAN, SDRDRV, SIO2MAN, SKHSYNTH, SKMSIN, SKSADPCM, SKSOUND, STRADPCM |
| IOP image | `MODULES/IOPRP300.IMG` |
| Data | `FILES.FOA` (256 MiB archive) |
| Movies | `MOVIES/ONEP_OP3.PSS`, `MOVIES/FO_1.PSS` (SCE MPEG-2 PSS) |

## Repository layout

| Path | Contents |
|---|---|
| `BozoEngine/` | The recompiler and native runtime: the pinned release, fetched when configuring (not in git) |
| `CMakeLists.txt`, `cmake/` | Recompile the ELF and the sound modules, and build `ffop-headless` |
| `bozo/` | The headless runner |
| `recomp/` | The symbol map of the stripped ELF and its reviewed names |
| `runtime/` | FFOP's overrides: the frame boundary, the CD mode setter, the sound modules' wiring |
| `tools/` | The override list, the sound modules' image list and the symbol map's reference helper |
| `launcher/` | The player's launcher (`FFOP Launcher.exe`, `ffop-launcher`): SDL3 and Dear ImGui, its own CMake project |
| `scripts/` | The one-command build (`ffop_build.py`) and the release updater (`apply_update.py`); disc extraction; disassembly and IRX helpers |
| `tests/` | The build and update scripts' tests |
| `docs/screenshots/` | Pictures of the BozoEngine port |
| `RECOMP_NOTES.md` | How the first port, on PS2Recomp, was brought up: its fixes and findings |
| `game/`, `build/` | Ignored by git: disc files, builds |

Everything derived from the game (disc files, generated code, builds, logs) stays outside this repository.
Never commit or redistribute it.

## Credits

- **The Bozos**: boubou666 and Arzaroth ([RecompWatcher](https://thebozos.github.io/RecompWatcher/) shows our projects).
- [BozoEngine](https://github.com/TheBozos/BozoEngine), The Bozos' MIT recompiler and native runtime, this port's engine.
- [PS2Recomp](https://github.com/ran-j/PS2Recomp) by ran-j and contributors (GPL-3.0), on which the port's first bring-up was built.
- *Fighting for One Piece* © Eiichiro Oda / Shueisha, Toei Animation, Bandai. This is an unofficial fan project, not affiliated with or endorsed by them.
