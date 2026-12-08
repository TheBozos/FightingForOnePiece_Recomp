"""The player-side release tools (scripts/ffop_build.py, apply_update.py) without game data."""
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import apply_update
import ffop_build

ENGINE = Path(os.environ.get('BOZO_ENGINE_DIR') or ROOT / 'BozoEngine')


class BuildTests(unittest.TestCase):
    def test_configure_starts_afresh_after_a_toolchain_change(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cache = root / 'CMakeCache.txt'
            cache.write_text('CMAKE_HOME_DIRECTORY:INTERNAL=' + ffop_build.ROOT +
                             '\nBOZO_ENGINE_DIR:PATH=engine\nHAVE_XINPUT_H:INTERNAL=\n', encoding='utf-8')
            (root / 'CMakeFiles').mkdir()
            (root / 'CMakeFiles/old-check').write_bytes(b'failed check')
            stamp = root / '.ffop-toolchain-key'
            stamp.write_text('before', encoding='utf-8')
            build = ffop_build.Build.__new__(ffop_build.Build)
            build.cmake_build = folder
            build.disc_dir = folder
            build.args = SimpleNamespace(build_type='Release', debug_info='no')
            build.ffmpeg_root = folder
            build.toolchain_key = lambda: 'after'
            build.tool = lambda name: name
            build.elf = lambda: str(root / 'own-elf')
            build.fetch_args = lambda: []
            commands = []

            def configure(command):
                self.assertFalse(cache.exists())
                self.assertFalse((root / 'CMakeFiles').exists())
                commands.append(command)
            build.run = configure
            build.step_configure()
            self.assertEqual(stamp.read_text(encoding='utf-8').strip(), 'after')
            self.assertIn('-DFFOP_WINDOW=ON', commands[0])
            self.assertIn('-DFFOP_GUI_SUBSYSTEM=ON', commands[0])
            self.assertIn('-DBOZO_FFMPEG_ROOT=' + folder.replace('\\', '/'), commands[0])

    def test_extract_takes_only_what_the_build_reads(self):
        build = ffop_build.Build.__new__(ffop_build.Build)
        build.state, build.disc_dir = {}, ''
        names = ['SLPS_255.45', 'SYSTEM.CNF', 'FILES.FOA', 'MOVIES/OP.PSS', 'MODULES/LIBSD.IRX', 'MODULES\\SKSOUND.IRX',
                 'MODULES/SIO2MAN.IRX', 'MODULES/SKSADPCM.IRX']
        self.assertEqual([n for n in names if build.wanted(n)],
                         ['SLPS_255.45', 'MODULES/LIBSD.IRX', 'MODULES\\SKSOUND.IRX', 'MODULES/SKSADPCM.IRX'])
        self.assertEqual(len(ffop_build.DISC_FILES), 9)

    def test_source_cleanup_cannot_escape_the_installation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'source'
            root.mkdir()
            outside = Path(folder) / 'outside'
            outside.mkdir()
            (outside / 'keep.txt').write_bytes(b'outside source')
            (root / 'release_files.txt').write_text('../outside/keep.txt\n', encoding='utf-8')
            with patch.object(ffop_build, 'ROOT', str(root)), self.assertRaises(ffop_build.BuildError):
                ffop_build.remove_stale_sources()
            self.assertEqual((outside / 'keep.txt').read_bytes(), b'outside source')

    def test_update_removes_files_a_release_dropped_and_keeps_player_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'source'
            root.mkdir()
            (root / 'release_files.txt').write_text('scripts/kept.py\n', encoding='utf-8')
            for name in ('scripts/kept.py', 'scripts/removed.py', 'custom/untouched.txt', 'game/save.dat'):
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b'player data or source')
            with patch.object(ffop_build, 'ROOT', str(root)):
                ffop_build.remove_stale_sources()
            self.assertFalse((root / 'scripts/removed.py').exists())
            for name in ('scripts/kept.py', 'custom/untouched.txt', 'game/save.dat'):
                self.assertEqual((root / name).read_bytes(), b'player data or source')

    def test_update_never_follows_a_source_directory_link(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'source'
            external = Path(folder) / 'external'
            root.mkdir()
            external.mkdir()
            (root / 'scripts').mkdir()
            (root / 'release_files.txt').write_text('scripts/kept.py\n', encoding='utf-8')
            (external / 'keep.txt').write_bytes(b'outside source')
            if sys.platform == 'win32':
                import _winapi
                _winapi.CreateJunction(str(external), str(root / 'scripts/linked'))
            else:
                (root / 'scripts/linked').symlink_to(external, target_is_directory=True)
            with patch.object(ffop_build, 'ROOT', str(root)):
                ffop_build.remove_stale_sources()
            self.assertEqual((external / 'keep.txt').read_bytes(), b'outside source')
            self.assertTrue((root / 'scripts/linked').exists())

    def test_build_dates_future_files_back_to_now_once(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'source'
            external = Path(folder) / 'external'
            (root / 'bozo/port').mkdir(parents=True)
            external.mkdir()
            now = ffop_build.time.time() + 60
            future, past = now + 12 * 3600, now - 3600
            for path, when in ((root / 'CMakeLists.txt', future), (root / 'bozo/port/a.cpp', future),
                               (root / 'bozo/port/b.cpp', past), (external / 'keep.txt', future)):
                path.write_bytes(b'x')
                os.utime(path, (when, when))
            os.utime(root / 'bozo', (future, future))
            if sys.platform == 'win32':
                import _winapi
                _winapi.CreateJunction(str(external), str(root / 'linked'))
            else:
                (root / 'linked').symlink_to(external, target_is_directory=True)
            self.assertEqual(ffop_build.clamp_future_mtimes([str(root), str(root / 'bozo')], now), 3)
            for name in ('CMakeLists.txt', 'bozo/port/a.cpp', 'bozo'):
                self.assertEqual(os.stat(root / name).st_mtime, now)
            self.assertEqual(os.stat(root / 'bozo/port/b.cpp').st_mtime, past)
            self.assertEqual(os.stat(external / 'keep.txt').st_mtime, future)
            stamp = ffop_build.tree_stamp(str(root), ffop_build.SOURCE_EXTS)
            self.assertEqual(ffop_build.clamp_future_mtimes([str(root)], now), 0)
            self.assertEqual(ffop_build.tree_stamp(str(root), ffop_build.SOURCE_EXTS), stamp)

    @staticmethod
    def release_source(folder, files):
        root = Path(folder) / 'source'
        for name, data in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(data)
        (root / 'release_files.txt').write_text(''.join(n + '\n' for n in sorted(files)) + 'release_files.txt\n',
                                                encoding='utf-8')
        return root

    @staticmethod
    def date(root, ns):
        for p in root.rglob('*'):
            if p.is_file():
                os.utime(p, ns=(ns, ns))

    @staticmethod
    def settle(root, out, now, kit=None):
        with patch.object(ffop_build, 'ROOT', str(root)), redirect_stdout(io.StringIO()):
            ffop_build.settle_source_times(str(out), kit, now_ns=now)

    def test_update_over_a_newer_build_dates_changed_files_now_and_restores_the_others(self):
        built, commit, now = 1_800_000_000 * 10**9, 1_799_990_000 * 10**9, 1_800_100_000 * 10**9
        with tempfile.TemporaryDirectory() as folder:
            root = self.release_source(folder, {'bozo/port/same.cpp': b'same', 'bozo/port/fixed.cpp': b'old',
                                                'BozoEngine/.release': b'0.1.0', 'BozoEngine/runtime/gs.cpp': b'old'})
            kit = Path(folder) / 'kit'
            (kit / 'deps/sdl3-src').mkdir(parents=True)
            (kit / 'deps/sdl3-src/SDL.c').write_bytes(b'old')
            (kit / 'deps/imgui-src').mkdir()
            (kit / 'deps/imgui-src/imgui.cpp').write_bytes(b'same')
            self.date(root, built - 10**12)
            self.date(kit, built - 10**12)
            out = Path(folder) / 'work'
            out.mkdir()
            self.settle(root, out, built, str(kit))
            for name, data in (('bozo/port/fixed.cpp', b'new'), ('bozo/port/added.cpp', b'added'),
                               ('BozoEngine/.release', b'0.1.1'), ('BozoEngine/runtime/gs.cpp', b'new')):
                (root / name).write_bytes(data)
            with open(root / 'release_files.txt', 'a', encoding='utf-8') as f:
                f.write('bozo/port/added.cpp\n')
            (kit / 'deps/sdl3-src/SDL.c').write_bytes(b'new')
            self.date(root, commit)
            self.date(kit, commit)
            self.settle(root, out, now, str(kit))
            for p in (root / 'bozo/port/same.cpp', kit / 'deps/imgui-src/imgui.cpp'):
                self.assertEqual(p.stat().st_mtime_ns, built - 10**12)
            for name in ('bozo/port/fixed.cpp', 'bozo/port/added.cpp', 'BozoEngine/.release', 'BozoEngine/runtime/gs.cpp'):
                self.assertEqual((root / name).stat().st_mtime_ns, now)
            self.assertEqual((kit / 'deps/sdl3-src/SDL.c').stat().st_mtime_ns, now)
            record = json.loads((out / ffop_build.SOURCE_TIMES).read_text(encoding='utf-8'))
            self.assertIn('source/BozoEngine/runtime/gs.cpp', record)
            self.assertIn('deps/sdl3-src/SDL.c', record)
            self.settle(root, out, now + 10**9, str(kit))
            self.assertEqual(json.loads((out / ffop_build.SOURCE_TIMES).read_text(encoding='utf-8')), record)
            self.assertEqual((root / 'bozo/port/same.cpp').stat().st_mtime_ns, built - 10**12)
            self.assertEqual((root / 'bozo/port/fixed.cpp').stat().st_mtime_ns, now)

    def test_a_coarse_file_system_records_the_time_it_kept(self):
        commit, now = 1_799_990_000 * 10**9, 1_800_100_000 * 10**9 + 123_456_789
        utime = os.utime

        def coarse(path, ns):
            utime(path, ns=tuple(t - t % (2 * 10**9) for t in ns))
        with tempfile.TemporaryDirectory() as folder:
            root = self.release_source(folder, {'bozo/port/a.cpp': b'a'})
            self.date(root, commit)
            out = Path(folder) / 'work'
            (out / 'build').mkdir(parents=True)
            (out / 'build/build.ninja').write_bytes(b'')
            with patch.object(ffop_build.os, 'utime', coarse):
                self.settle(root, out, now)
                kept = (root / 'bozo/port/a.cpp').stat().st_mtime_ns
                with patch.object(ffop_build, 'sha1_file', side_effect=AssertionError('hashed again')):
                    self.settle(root, out, now + 10**9)
            self.assertEqual((root / 'bozo/port/a.cpp').stat().st_mtime_ns, kept)

    def test_a_corrupt_record_or_a_missing_file_is_not_an_error(self):
        commit, now = 1_799_990_000 * 10**9, 1_800_100_000 * 10**9
        with tempfile.TemporaryDirectory() as folder:
            root = self.release_source(folder, {'bozo/port/a.cpp': b'a', 'bozo/port/gone.cpp': b'g'})
            (root / 'bozo/port/gone.cpp').unlink()
            self.date(root, commit)
            out = Path(folder) / 'work'
            (out / 'build').mkdir(parents=True)
            (out / 'build/build.ninja').write_bytes(b'')
            (out / ffop_build.SOURCE_TIMES).write_text('{not json', encoding='utf-8')
            self.settle(root, out, now)
            self.assertEqual((root / 'bozo/port/a.cpp').stat().st_mtime_ns, now)
            record = json.loads((out / ffop_build.SOURCE_TIMES).read_text(encoding='utf-8'))
            self.assertNotIn('source/bozo/port/gone.cpp', record)

    def test_a_file_it_cannot_date_is_skipped(self):
        commit, now = 1_799_990_000 * 10**9, 1_800_100_000 * 10**9
        with tempfile.TemporaryDirectory() as folder:
            root = self.release_source(folder, {'bozo/port/a.cpp': b'a'})
            self.date(root, commit)
            out = Path(folder) / 'work'
            (out / 'build').mkdir(parents=True)
            (out / 'build/build.ninja').write_bytes(b'')
            with patch.object(ffop_build.os, 'utime', side_effect=PermissionError('not yours')):
                self.settle(root, out, now)
            self.assertEqual((root / 'bozo/port/a.cpp').stat().st_mtime_ns, commit)

    @unittest.skipIf(os.name == 'nt', 'symbolic links need privileges on Windows')
    def test_a_linked_file_is_not_followed(self):
        commit, now = 1_799_990_000 * 10**9, 1_800_100_000 * 10**9
        with tempfile.TemporaryDirectory() as folder:
            outside = Path(folder) / 'outside.c'
            outside.write_bytes(b'x')
            os.utime(outside, ns=(commit, commit))
            root = self.release_source(folder, {'bozo/port/a.cpp': b'a'})
            kit = Path(folder) / 'kit'
            (kit / 'deps').mkdir(parents=True)
            (kit / 'deps/link.c').symlink_to(outside)
            out = Path(folder) / 'work'
            (out / 'build').mkdir(parents=True)
            (out / 'build/build.ninja').write_bytes(b'')
            self.settle(root, out, now, str(kit))
            self.assertEqual(outside.stat().st_mtime_ns, commit)

    def test_first_build_keeps_past_times_and_dates_future_ones_now(self):
        now = 1_800_000_000 * 10**9
        with tempfile.TemporaryDirectory() as folder:
            root = self.release_source(folder, {'bozo/port/a.cpp': b'a', 'CMakeLists.txt': b'project'})
            self.date(root, now - 10**12)
            os.utime(root / 'CMakeLists.txt', ns=(now + 3 * 3600 * 10**9,) * 2)
            out = Path(folder) / 'work'
            out.mkdir()
            self.settle(root, out, now)
            self.assertEqual((root / 'bozo/port/a.cpp').stat().st_mtime_ns, now - 10**12)
            self.assertEqual((root / 'CMakeLists.txt').stat().st_mtime_ns, now)

    def test_update_without_a_record_over_a_build_dates_everything_now(self):
        commit, now = 1_799_990_000 * 10**9, 1_800_100_000 * 10**9
        with tempfile.TemporaryDirectory() as folder:
            root = self.release_source(folder, {'bozo/port/a.cpp': b'a'})
            self.date(root, commit)
            out = Path(folder) / 'work'
            (out / 'build').mkdir(parents=True)
            (out / 'build/build.ninja').write_bytes(b'')
            self.settle(root, out, now)
            self.assertEqual((root / 'bozo/port/a.cpp').stat().st_mtime_ns, now)

    def test_a_checkout_keeps_its_times(self):
        now = 1_800_000_000 * 10**9
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'source'
            root.mkdir()
            (root / 'CMakeLists.txt').write_bytes(b'project')
            os.utime(root / 'CMakeLists.txt', ns=(now - 10**12,) * 2)
            self.settle(root, Path(folder), now)
            self.assertEqual((root / 'CMakeLists.txt').stat().st_mtime_ns, now - 10**12)
            self.assertFalse((Path(folder) / ffop_build.SOURCE_TIMES).exists())

    def disc_folder(self, folder, name, data=b'elf'):
        (Path(folder) / name).write_bytes(data)
        build = ffop_build.Build.__new__(ffop_build.Build)
        build.args, build.state, build.disc_dir = SimpleNamespace(disc=folder), {}, str(Path(folder) / 'work')
        return build

    def test_verify_takes_the_japanese_disc_and_its_recomp_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            build = self.disc_folder(folder, 'SLPS_255.45')
            digest = ffop_build.hashlib.sha1(b'elf').hexdigest()
            with patch.object(ffop_build, 'BOOT_SHA1', digest), redirect_stdout(io.StringIO()):
                self.assertEqual(build.step_verify(), 'SLPS_255.45')
            self.assertEqual(build.elf(), str(Path(folder) / 'work' / 'SLPS_255.45'))
            self.assertEqual(build.symbol_map(), str(ROOT / 'recomp' / 'ffop_symbols.txt'))

    def test_check_answers_the_disc_by_name(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'SLPS_255.45').write_bytes(b'elf')
            with patch.object(ffop_build, 'BOOT_SHA1', ffop_build.hashlib.sha1(b'elf').hexdigest()), \
                    redirect_stdout(io.StringIO()) as printed:
                self.assertEqual(ffop_build.check_disc(folder), 0)
            self.assertIn('OK Japanese disc (SLPS-25545)', printed.getvalue())

    def test_extract_replaces_another_elf_of_the_same_size(self):
        with tempfile.TemporaryDirectory() as folder:
            build = self.disc_folder(folder, 'SLPS_255.45', b'elf')
            work = Path(build.disc_dir)
            work.mkdir()
            (work / 'SLPS_255.45').write_bytes(b'old')
            with patch.object(ffop_build, 'BOOT_SHA1', ffop_build.hashlib.sha1(b'elf').hexdigest()), \
                    redirect_stdout(io.StringIO()):
                build.extract_files(folder)
            self.assertEqual((work / 'SLPS_255.45').read_bytes(), b'elf')

    def test_verify_names_the_disc_a_damaged_copy_should_be(self):
        with tempfile.TemporaryDirectory() as folder:
            build = self.disc_folder(folder, 'SLPS_255.45')
            with self.assertRaises(ffop_build.BuildError) as raised:
                build.step_verify()
            self.assertIn('expected e445f2af578e3780bcd7f59cf57c57b491f3c747', str(raised.exception))
            self.assertIn('SLPS-25545', str(raised.exception))

    def test_verify_refuses_another_game(self):
        with tempfile.TemporaryDirectory() as folder:
            build = self.disc_folder(folder, 'SLUS_212.16')
            with self.assertRaises(ffop_build.BuildError) as raised:
                build.step_verify()
            self.assertIn('boots SLUS_212.16', str(raised.exception))
            self.assertIn('SLPS-25545', str(raised.exception))

    def test_verify_names_the_disc_for_a_folder_without_a_boot_file(self):
        with tempfile.TemporaryDirectory() as folder:
            build = self.disc_folder(folder, 'readme.txt')
            with self.assertRaises(ffop_build.BuildError) as raised:
                build.step_verify()
            self.assertIn('no boot file found', str(raised.exception))
            self.assertIn('SLPS-25545', str(raised.exception))

    @unittest.skipUnless((ENGINE / 'tools/native_pack/ps2_disc.py').is_file(), 'no BozoEngine checkout')
    def test_check_refuses_a_file_that_is_not_a_disc(self):
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / 'zeros.iso'
            image.write_bytes(bytes(1 << 20))
            out = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts/ffop_build.py'), '--engine', str(ENGINE),
                                  '--check', '--disc', str(image)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 universal_newlines=True)
            self.assertEqual(out.returncode, 1)
            self.assertIn('ERROR verify', out.stdout)
            self.assertIn('is not an ISO9660 disc image', out.stdout)


class UpdateTests(unittest.TestCase):
    def test_update_refuses_a_zip_of_another_layout(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'other.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('SoulCaliburIII_Recomp/FFOP Launcher.exe', b'x')
            archive = apply_update.Archive(str(path))
            with self.assertRaises(apply_update.UpdateError):
                apply_update.checked_names(archive, '0.1.0')
            archive.close()

    def test_update_refuses_the_players_folders(self):
        for name in ('build/x.o', 'game/ffop', 'update/staging/x'):
            with tempfile.TemporaryDirectory() as folder, self.subTest(name):
                path = Path(folder) / 'bad.zip'
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr('FightingForOnePiece_Recomp/FFOP Launcher.exe', b'x')
                    archive.writestr('FightingForOnePiece_Recomp/source/release.ini', b'version = 0.1.0\n')
                    archive.writestr('FightingForOnePiece_Recomp/' + name, b'x')
                archive = apply_update.Archive(str(path))
                with self.assertRaises(apply_update.UpdateError):
                    apply_update.checked_names(archive, '0.1.0')
                archive.close()

    def test_update_refuses_another_version(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'old.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('FightingForOnePiece_Recomp/FFOP Launcher.exe', b'x')
                archive.writestr('FightingForOnePiece_Recomp/source/release.ini', b'version = 0.1.0\n')
            archive = apply_update.Archive(str(path))
            with self.assertRaises(apply_update.UpdateError):
                apply_update.checked_names(archive, '0.2.0')
            archive.close()

    def linux_release(self, folder):
        path = Path(folder) / 'FightingForOnePiece_Recomp-0.1.1-linux.tar.gz'
        with tarfile.open(path, 'w:gz') as tf:
            for name, data, mode in (('ffop-launcher', b'\x7fELF launcher', 0o755),
                                     ('source/release.ini', b'version = 0.1.1\n', 0o644),
                                     ('source/scripts/ffop_build.py', b'print()\n', 0o644)):
                info = tarfile.TarInfo('FightingForOnePiece_Recomp/' + name)
                info.size, info.mode = len(data), mode
                tf.addfile(info, io.BytesIO(data))
        digest = apply_update.hashlib.sha256(path.read_bytes()).hexdigest()
        Path(str(path) + '.sha256').write_text('%s  %s\n' % (digest, path.name), encoding='utf-8')
        return path

    def test_update_installs_a_linux_release_with_its_launcher_executable(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.linux_release(folder)
            install = Path(folder) / 'install'
            (install / 'game').mkdir(parents=True)
            (install / 'game/keep.txt').write_bytes(b'player')
            out = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts/apply_update.py'), '--zip', str(path),
                                  '--sha256', str(path) + '.sha256', '--version', '0.1.1', '--install', str(install),
                                  '--keep-zip'], stdout=subprocess.PIPE, universal_newlines=True)
            self.assertEqual(out.returncode, 0, out.stdout)
            self.assertIn('done 0.1.1', out.stdout)
            self.assertTrue(os.access(install / 'ffop-launcher', os.X_OK) or sys.platform == 'win32')
            self.assertEqual((install / 'source/scripts/ffop_build.py').read_bytes(), b'print()\n')
            self.assertEqual((install / 'game/keep.txt').read_bytes(), b'player')

    def test_update_refuses_a_damaged_download(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.linux_release(folder)
            Path(str(path) + '.sha256').write_text('0' * 64 + '\n', encoding='utf-8')
            out = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts/apply_update.py'), '--zip', str(path),
                                  '--sha256', str(path) + '.sha256', '--version', '0.1.1', '--install',
                                  str(Path(folder) / 'install'), '--keep-zip'], stdout=subprocess.PIPE,
                                 universal_newlines=True)
            self.assertEqual(out.returncode, 1)
            self.assertIn('error the download is damaged', out.stdout)

    def test_update_refuses_a_link_in_a_linux_release(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'linked.tar.gz'
            with tarfile.open(path, 'w:gz') as tf:
                link = tarfile.TarInfo('FightingForOnePiece_Recomp/source/escape')
                link.type, link.linkname = tarfile.SYMTYPE, '/etc'
                tf.addfile(link)
            with self.assertRaises(apply_update.UpdateError):
                apply_update.Archive(str(path))

class LinuxBuildTests(unittest.TestCase):
    def test_missing_tools_are_named_with_the_distribution_command(self):
        with patch.object(ffop_build.shutil, 'which', lambda name, **_k: None if name == 'ninja' else '/usr/bin/' + name), \
                patch.object(ffop_build.subprocess, 'run', lambda cmd, **_k: SimpleNamespace(
                    returncode=1 if cmd[-1] in ('libavutil', 'x11', 'wayland-client') else 0)):
            missing = ffop_build.linux_missing()
        self.assertEqual(missing, ['ninja', 'FFmpeg (libavutil)', 'X11 or Wayland (x11 or wayland-client)'])
        with patch.object(ffop_build, 'linux_family', lambda: 'fedora'):
            self.assertIn('sudo dnf install', ffop_build.linux_missing_message(missing))
        with patch.object(ffop_build, 'linux_family', lambda: None):
            self.assertIn('sudo apt install', ffop_build.linux_missing_message(missing))

    def test_a_linux_kit_gives_the_libraries_sources_and_keeps_the_system_toolchain(self):
        with tempfile.TemporaryDirectory() as folder:
            kit = Path(folder) / 'kit'
            (kit / 'deps').mkdir(parents=True)
            (kit / 'kit_manifest.json').write_text('{"platform": "linux"}')
            args = SimpleNamespace(out=str(Path(folder) / 'out'), game=None, toolchain=None, fetch_cache=None,
                                   debug_info=None, kit=str(kit), no_kit=False)
            build = ffop_build.Build(args)
            self.assertEqual(build.kit, str(kit))
            self.assertIsNone(args.toolchain)
            self.assertIsNone(build.ffmpeg_root)
            self.assertEqual(args.fetch_cache, str(kit / 'deps'))


class RecompLauncherTests(unittest.TestCase):
    """What RecompLauncher (recomplauncher.com/sdk) runs: ffop_build.py's progress lines and disc defaults. Adapted
    from DC_Recomp's (TheBozos/DC_Recomp#67)."""

    def test_progress_lines_follow_the_steps(self):
        self.assertEqual(ffop_build.progress_line(('PROGRESS', 'verify', '1/7', 'Checking the disc')),
                         'progress 0.000 Checking the disc')
        before = sum(ffop_build.STEP_WEIGHTS[s] for s in ffop_build.STEPS[:ffop_build.STEPS.index('compile')])
        half = (before + ffop_build.STEP_WEIGHTS['compile'] / 2) / sum(ffop_build.STEP_WEIGHTS.values())
        self.assertEqual(ffop_build.progress_line(('PERCENT', 'compile', 50)),
                         'progress %.3f Compiling (this takes a while) (50%%)' % half)
        for other in (('SKIP', 'verify', '1/7'), ('DONE', 'stage', '7/7', 1.0), ('INFO', 'total', '1 s'),
                      ('ERROR', 'compile', 'x')):
            self.assertIsNone(ffop_build.progress_line(other))
        self.assertEqual(set(ffop_build.STEP_WEIGHTS), set(ffop_build.STEPS))
        shares = []
        for step in ffop_build.STEPS:
            for parts in (('PROGRESS', step, '', ''), ('PERCENT', step, 37), ('PERCENT', step, 100)):
                shares.append(float(ffop_build.progress_line(parts).split()[1]))
        self.assertEqual(shares, sorted(shares))
        self.assertTrue(0 <= shares[0] and shares[-1] < 1)

    def test_a_missing_disc_says_why_and_an_earlier_build_keeps_one(self):
        with tempfile.TemporaryDirectory() as folder:
            def run(*extra):
                return subprocess.run([sys.executable, '-I', '-X', 'utf8', str(ROOT / 'scripts' / 'ffop_build.py'),
                                       '--out', str(Path(folder) / 'build'), '--game', str(Path(folder) / 'game')]
                                      + list(extra), capture_output=True, text=True, encoding='utf-8')
            r = run('--progress-lines')
            self.assertEqual(r.returncode, 1)
            self.assertIn('ERROR verify no disc image given', r.stdout.strip().splitlines()[-1])

    @unittest.skipUnless((ENGINE / 'tools/native_pack/ps2_disc.py').is_file(), 'no BozoEngine checkout')
    def test_the_disc_kept_by_an_earlier_build_is_the_default(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'game').mkdir()
            (Path(folder) / 'game' / 'disc.iso').write_bytes(b'\0' * 65536)
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(ROOT / 'scripts' / 'ffop_build.py'), '--engine',
                                str(ENGINE), '--out', str(Path(folder) / 'build'), '--game', str(Path(folder) / 'game'),
                                '--check'], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 1)
            self.assertIn('ERROR verify', r.stdout)
            self.assertNotIn('no disc image given', r.stdout)

if __name__ == '__main__':
    unittest.main()
