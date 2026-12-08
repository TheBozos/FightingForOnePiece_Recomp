"""The release tools (scripts/make_release.py, recomplauncher.json) without game data."""
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import apply_update
import ffop_build
import make_release

TOP = 'FightingForOnePiece_Recomp'
REQUIRED = (
    'FFOP Launcher.exe', 'README.txt', 'CHANGELOG.md', 'recomplauncher.json', 'LICENSES/%s/LICENSE' % TOP,
    'LICENSES/BozoEngine/LICENSE', 'source/release.ini', 'kit/kit_manifest.json',
    'kit/python/python.exe', 'source/scripts/ffop_build.py', 'source/BozoEngine/CMakeLists.txt',
    'kit/deps/sdl3-src/CMakeLists.txt', 'kit/deps/imgui-src/imgui.cpp',
)
ENGINE = Path(os.environ.get('BOZO_ENGINE_DIR') or ROOT / 'BozoEngine')


def release_zip(path, extra=()):
    with zipfile.ZipFile(path, 'w') as archive:
        for name in REQUIRED:
            archive.writestr(TOP + '/' + name, b'fixture')
        for name, data in extra:
            archive.writestr(name, data)


class ReleaseTests(unittest.TestCase):
    def test_source_export_drains_archive_padding_before_waiting(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            archive = base / 'source.tar'
            content = b'native source archive\n'
            with tarfile.open(archive, 'w') as tar:
                entry = tarfile.TarInfo('source.txt')
                entry.size = len(content)
                tar.addfile(entry, io.BytesIO(content))
            producer = base / 'producer.py'
            producer.write_text('import sys\nfrom pathlib import Path\n'
                                'sys.stdout.buffer.write(Path(sys.argv[1]).read_bytes())\n'
                                'sys.stdout.buffer.write(bytes(1048576))\n', encoding='utf-8')
            command = [sys.executable, str(producer), str(archive)]
            code = ('import sys; sys.path.insert(0, %r); import make_release; '
                    'make_release.extract_tar_stream(%r, %r, %r)' %
                    (str(ROOT / 'scripts'), command, str(base / 'out'), folder))
            subprocess.run([sys.executable, '-c', code], check=True, timeout=15)
            self.assertEqual((base / 'out/source.txt').read_bytes(), content)

    def test_release_zip_has_one_folder_and_the_files_a_release_needs(self):
        with tempfile.TemporaryDirectory() as folder:
            good = Path(folder) / 'good.zip'
            release_zip(good)
            self.assertEqual(make_release.verify_zip(good), [])
            other = Path(folder) / 'other.zip'
            release_zip(other, [(TOP + '-0.1.0-bozo/README.txt', b'x')])
            self.assertTrue(any('top folders' in p for p in make_release.verify_zip(other)))

    def test_release_rejects_game_files(self):
        with tempfile.TemporaryDirectory() as folder:
            cases = [(TOP + '/source/hidden.dat', b'\x7fELF' + b'\0' * 100, 'an ELF file'),
                     (TOP + '/game/SLPS_255.45', b'x', 'named like a file of the game'),
                     (TOP + '/source/FILES.FOA', b'x', 'named like a file of the game'),
                     (TOP + '/source/MODULES/SDRDRV.IRX', b'x', 'named like a file of the game'),
                     (TOP + '/source/PS2Recomp/runtime.cpp', b'x', 'PS2Recomp')]
            for name, data, problem in cases:
                path = Path(folder) / 'bad.zip'
                release_zip(path, [(name, data)])
                self.assertTrue(any(problem in p for p in make_release.verify_zip(path)), name)

    def linux_release(self, folder, extra=()):
        stage = Path(folder) / 'stage'
        for name in make_release.LINUX_REQUIRED:
            file = stage / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b'\x7fELF launcher' if name == 'ffop-launcher' else b'version = 0.1.1\n')
        (stage / 'ffop-launcher').chmod(0o755)
        for name, data in extra:
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            (stage / name).write_bytes(data)
        path = Path(folder) / (TOP + '-0.1.1-linux.tar.gz')
        make_release.tar_dir(str(stage), str(path), TOP, 1700000000)
        return path

    def test_linux_release_has_one_folder_the_launcher_and_no_other_elf(self):
        with tempfile.TemporaryDirectory() as folder:
            good = self.linux_release(folder)
            self.assertEqual(make_release.verify_tar(str(good)), [])
            with tarfile.open(good) as tf:
                if sys.platform != 'win32':
                    self.assertEqual(tf.getmember(TOP + '/ffop-launcher').mode, 0o755)
                self.assertEqual(tf.getmember(TOP + '/README.txt').mode, 0o644)
            bad = self.linux_release(folder, [('source/tool', b'\x7fELF other'), ('game/SLPS_255.45', b'x')])
            problems = make_release.verify_tar(str(bad))
            self.assertTrue(any('source/tool: an ELF file' in p for p in problems), problems)
            self.assertTrue(any('SLPS_255.45' in p for p in problems), problems)

    def test_linux_release_is_reproducible(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.assertEqual(self.linux_release(a).read_bytes(), self.linux_release(b).read_bytes())

    def test_update_installs_a_linux_release_made_by_make_release(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.linux_release(folder)
            make_release.write_sha256(str(path))
            install = Path(folder) / 'install'
            (install / 'game').mkdir(parents=True)
            (install / 'game/keep.txt').write_bytes(b'player')
            out = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts/apply_update.py'), '--zip', str(path),
                                  '--sha256', str(path) + '.sha256', '--version', '0.1.1', '--install', str(install),
                                  '--keep-zip'], stdout=subprocess.PIPE, universal_newlines=True)
            self.assertEqual(out.returncode, 0, out.stdout)
            self.assertIn('done 0.1.1', out.stdout)
            self.assertTrue(os.access(install / 'ffop-launcher', os.X_OK) or sys.platform == 'win32')
            self.assertEqual((install / 'game/keep.txt').read_bytes(), b'player')

    def test_release_manifest_versions_done(self):
        manifest = (ROOT / 'recomplauncher.json').read_bytes()
        shipped = json.loads(make_release.release_manifest(manifest, '9.8.7'))
        self.assertEqual(shipped['prepare']['done'], ['{install}/game/built_9.8.7.ini'])
        with self.assertRaises(make_release.ReleaseError):
            make_release.release_manifest(manifest.replace(b'built_from.ini', b'other.ini'), '9.8.7')


class RecompLauncherTests(unittest.TestCase):
    """recomplauncher.json (RecompLauncher's manifest, recomplauncher.com/sdk) and what it runs."""

    def manifest(self):
        return json.loads((ROOT / 'recomplauncher.json').read_text(encoding='utf-8'))

    def test_the_weights_are_the_launchers(self):
        text = (ROOT / 'launcher' / 'src' / 'build_model.cpp').read_text(encoding='utf-8')
        launcher = {k: int(v) for k, v in re.findall(r'\{"([a-z]+)", (\d+)\}', text)}
        self.assertEqual(ffop_build.STEP_WEIGHTS, launcher)

    def test_manifest_runs_what_the_release_ships(self):
        m = self.manifest()
        self.assertEqual(m['format'], 1)
        self.assertEqual(m['repo'], make_release.REPO)
        disc = m['inputs'][0]
        self.assertEqual(disc['id'], 'game')
        self.assertEqual(disc['check']['ids'], [re.search(r'[A-Z]{4}-\d{5}', ffop_build.WHAT).group()])
        prepare, start = m['prepare'], m['start']
        self.assertEqual(prepare['program'], ['kit/python/python.exe', 'kit/python3'])
        self.assertIn('kit/python/python.exe', REQUIRED)
        self.assertIn('kit/python3', make_release.LINUX_REQUIRED)
        self.assertIn('{install}/source/scripts/ffop_build.py', prepare['args'])
        self.assertIn('source/scripts/ffop_build.py', REQUIRED)
        self.assertTrue(prepare['keeps_copy'])
        self.assertEqual([a for a in prepare['args'] if '{input:game}' in a], ['--disc={input:game}'])
        help_text = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts' / 'ffop_build.py'), '--help'],
                                   capture_output=True, text=True, check=True).stdout
        for flag in (a.split('=', 1)[0] for a in prepare['args'] if a.startswith('--')):
            self.assertIn(flag, help_text)
        self.assertIn('--progress-lines', prepare['args'])
        self.assertEqual(prepare['done'], ['{install}/game/built_from.ini'])
        self.assertEqual(prepare['args'][prepare['args'].index('--game') + 1], '{install}/game')
        self.assertEqual(start['program'], ['game/' + ffop_build.GAME_EXE + '.exe', 'game/' + ffop_build.GAME_EXE])
        self.assertEqual(start['args'], ['--elf', '{install}/game/' + ffop_build.BOOT, '--iso',
                                         '{install}/game/disc.iso'])
        self.assertEqual(start['env'], {'PS2X_USER_DIR': '{data}'})
        self.assertEqual(m['saves'], ['{data}/mc0', '{data}/mc1'])

    def test_settings_are_keys_the_game_reads(self):
        m = self.manifest()
        files = {c.get('id', 'video'): c['file'][0]['path'] for c in m['config']}
        self.assertEqual(files, {'video': '{data}/video.ini'})
        video_source = ENGINE / 'runtime' / 'app' / 'video_settings.cpp'
        video_keys = (set(re.findall(r'name == "([a-z_]+)"', video_source.read_text(encoding='utf-8')))
                      if video_source.is_file() else None)
        ids = [s['id'] for s in m['settings']]
        self.assertEqual(len(ids), len(set(ids)))
        for setting in m['settings']:
            self.assertNotIn('in', setting, setting['id'])
            keys = set(setting['defaults'])
            for choice in setting['choices']:
                self.assertEqual(set(choice['set']), keys, setting['id'])
            for key in keys:
                section, name = key.split('/')
                self.assertEqual(section, 'video', setting['id'])
                if video_keys is not None:
                    self.assertIn(name, video_keys)
            values = [c['set'][k] for c in setting['choices'] for k in keys]
            self.assertEqual(len(values), len(set(values)), setting['id'])
            self.assertIn(setting['defaults'], [c['set'] for c in setting['choices']], setting['id'])

    def test_release_zip_carries_the_manifest_at_its_top(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'no_manifest.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                for name in REQUIRED:
                    if name != 'recomplauncher.json':
                        archive.writestr(TOP + '/' + name, b'fixture')
            self.assertIn(TOP + '/recomplauncher.json is missing', make_release.verify_zip(str(path)))


if __name__ == '__main__':
    unittest.main()
