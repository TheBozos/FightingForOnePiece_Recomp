# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/). A release's section is the release notes' "What's new" and the launcher's.

## [Unreleased]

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
