# Release checklist

Use a scratch user folder for every automated run. Keep game data and generated code out of Git and release zips.
A successful build is not a publication: this checklist records what was actually verified, and the owner publishes the
draft by hand.

v0.2.0 (engine BozoEngine 0.7.47) adds the cheats (Cheats tab in F2, `FFOP_NO_AI`, `FFOP_INFINITE_HEALTH`,
`FFOP_ONE_HIT_KO`). Checked headless on Fighting Mode (Luffy vs Sanji, pad script): without cheats both sides lose
health, `FFOP_NO_AI=1` leaves 1P unhit, `FFOP_INFINITE_HEALTH=12` keeps both at 800 and `FFOP_ONE_HIT_KO=1` empties 1P
on the first hit; in the window, `FFOP_ONE_HIT_KO=2` gave K.O and "1P Win" on the first hit.

v0.1.1 (engine BozoEngine 0.7.47) fixes what a side-by-side run against PCSX2 (scph10000, software renderer) found:
pale boxes behind the title and HUD after a skipped movie, and the movies playing at twice their speed. On the same
route the title, menus, character and stage select, VS screen and a Training fight (Luffy vs Zoro, Party's Bar) match
PCSX2's screens; the opening movie's sound and the character select music match its level and spectrum within 1 dB.

v0.1.0, the first release (engine BozoEngine 0.7.47). Before tagging: the test build of the release workflow
(run 48169955618) made the zip, the sources zip and the Linux archive and passed its smoke checks on both systems; the
Linux archive built and ran the game from the disc locally. The game's own code has not yet been built on Windows (it
needs the disc): the first player build on Windows is the open check.

## Source and CI

- [x] BozoEngine is a release of the engine, pinned by version and SHA-256 in `cmake/bozo_engine.json`.
- [x] No PS2Recomp gitlink, CMake target or runner script remains.
- [x] Release-tool CI passes on Windows and Linux; the tagged release build passes.
- [ ] `ffop-headless --frames 3000` matches the previous `master` (EE cycles, vblanks, call counts) unless the change
  meant to move it.

## Timing, rendering and sound

- [x] The window holds 60 game frames a second from the logos to a fight.
- [ ] Movies (`MOVIES/*.PSS`) play at their cadence with their soundtracks.
- [x] Music, sound effects and voices sound right: no crackle or noise (a `--wav` capture's spectrogram).
- [ ] F2 Controls/Video and fullscreen switching on the final package.

## Packages

- [x] `FightingForOnePiece_Recomp-<version>.zip` contains one `FightingForOnePiece_Recomp/` folder.
- [x] The player zip passes `make_release.py --verify-zip` and its SHA-256 check. It contains no game file.
- [ ] The corresponding-source zip and the licences accompany the release.
- [x] README states Windows 10 1903 or newer, a 64-bit CPU, OpenGL 3.3 and about 5 GB free.
- [ ] Extract the player zip, then build from the disc with only its bundled kit, offline.
- [ ] Test a path with spaces/non-ASCII, cancellation/resume, Play and restart.
- [x] `FightingForOnePiece_Recomp-<version>-linux.tar.gz` contains one `FightingForOnePiece_Recomp/` folder with
  `ffop-launcher` (0755), passes `make_release.py --verify-zip` and its SHA-256 check, and contains no game file.
- [x] Linux: extract the archive, then build from the disc with the system's toolchain and the archive's kit (a
  test build of `1c138a1`, under `Jérôme Games/`: 55 s, then the game started as `recomplauncher.json` starts it).

## Clean-PC and player acceptance

- [ ] On a fresh standard-user Windows installation: SmartScreen/Mark of the Web, Defender, no MSYS2/Python/git
  installed.
- [ ] A gamepad and 150%/200% display scaling checked on real hardware.
- [ ] Existing memory cards read correctly; movies, menus and fights feel right to the owner.
- [ ] Remaining limitations are recorded in the release notes before publication.

The development PC can verify the build-kit flow in a VM and under Proton, but cannot prove the fresh-OS, SmartScreen or
real high-DPI checks by itself.
