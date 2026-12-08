# Release checklist

Use a scratch user folder for every automated run. Keep game data and generated code out of Git and release zips.
A successful build is not a publication: this checklist records what was actually verified, and the owner publishes the
draft by hand.

## Source and CI

- [x] BozoEngine is a release of the engine, pinned by version and SHA-256 in `cmake/bozo_engine.json`.
- [x] No PS2Recomp gitlink, CMake target or runner script remains.
- [ ] Release-tool CI passes on Windows and Linux; the tagged release build passes.
- [ ] `ffop-headless --frames 3000` matches the previous `master` (EE cycles, vblanks, call counts) unless the change
  meant to move it.

## Timing, rendering and sound

- [ ] The window holds 60 game frames a second from the logos to a fight.
- [ ] Movies (`MOVIES/*.PSS`) play at their cadence with their soundtracks.
- [ ] Music, sound effects and voices sound right: no crackle or noise (a `--wav` capture's spectrogram).
- [ ] F2 Controls/Video and fullscreen switching on the final package.

## Packages

- [ ] `FightingForOnePiece_Recomp-<version>.zip` contains one `FightingForOnePiece_Recomp/` folder.
- [ ] The player zip passes `make_release.py --verify-zip` and its SHA-256 check. It contains no game file.
- [ ] The corresponding-source zip and the licences accompany the release.
- [ ] README states Windows 10 1903 or newer, a 64-bit CPU, OpenGL 3.3 and about 5 GB free.
- [ ] Extract the player zip, then build from the disc with only its bundled kit, offline.
- [ ] Test a path with spaces/non-ASCII, cancellation/resume, Play and restart.
- [ ] `FightingForOnePiece_Recomp-<version>-linux.tar.gz` contains one `FightingForOnePiece_Recomp/` folder with
  `ffop-launcher` (0755), passes `make_release.py --verify-zip` and its SHA-256 check, and contains no game file.
- [ ] Linux: extract the archive, then build from the disc with the system's toolchain and the archive's kit; the
  launcher's selftest drives the build, Play and close.

## Clean-PC and player acceptance

- [ ] On a fresh standard-user Windows installation: SmartScreen/Mark of the Web, Defender, no MSYS2/Python/git
  installed.
- [ ] A gamepad and 150%/200% display scaling checked on real hardware.
- [ ] Existing memory cards read correctly; movies, menus and fights feel right to the owner.
- [ ] Remaining limitations are recorded in the release notes before publication.

The development PC can verify the build-kit flow in a VM and under Proton, but cannot prove the fresh-OS, SmartScreen or
real high-DPI checks by itself.
