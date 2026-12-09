# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/). A release's section is the release notes' "What's new" and the launcher's.

## [Unreleased]

## [0.2.0] - 2026-12-09

### Added
- **Cheats** in a new Cheats tab of the settings window (F2), all off by default and never saved: the computer's
  fighters do nothing, and by side (1P, 2P) infinite health and one-hit KO. `FFOP_NO_AI=1`, `FFOP_INFINITE_HEALTH` and
  `FFOP_ONE_HIT_KO` (`1`, `2` or `12`) turn them on at launch, `ffop-headless` included.

## [0.1.1] - 2026-12-09

### Fixed
- After a movie skipped with START, pale boxes no longer show behind the title's logo and text and behind the
  fight HUD.
- The movies and their sound play at their own speed; they ran twice as fast.

## [0.1.0] - 2026-12-08

### Added
- The first release: Fighting for One Piece (Japan, SLPS-25545) as a native PC game on BozoEngine, built on the
  player's PC from their own disc. Windows gets a zip with the launcher (`FFOP Launcher.exe`), the code and a build kit
  (compiler, CMake, Ninja, FFmpeg for the movies, Python). Linux gets a tarball with `ffop-launcher` and the code, built
  with the system's compiler. Nothing of the game is in either download.
- The launcher checks the disc image, prepares the game once (it recompiles the game's code and its sound modules,
  then builds `ffop`), starts it, and updates to a new release. RecompLauncher support: releases carry a
  `recomplauncher.json`.
- The whole game runs natively: the logos and movies, the title, menus, character select and VS screen, the fights on
  the eight stages (fighters with their ink outlines, hit effects, HUD), music, sound effects and voices. Fighting Mode,
  VS Fight (against the CPU or a second pad), Training, Option, Gamble, Recording and Replay, with the memory card's
  saves and loads.
- The window holds the game to 60 frames a second. F2 opens BozoEngine's settings: controls, display mode, frame rate,
  render scale and texture upscaling.
- Saves, settings and logs are in `%APPDATA%\FightingForOnePiece_Recomp` on Windows and
  `~/.local/share/fightingforonepiece_recomp` on Linux.

### Known limits
- The first build on Windows is the first time the game's code meets the kit's compiler there: the release workflow
  checks the kit and the launcher, but it cannot build the game without a disc. Report a failed **Prepare the game**
  with the launcher's log.
- A replay of a fight against the CPU can part from the recorded fight: the game never seeds its random generator, and
  Recording's character select draws a number Replay's path does not. A fight between two pads replays hit for hit.
