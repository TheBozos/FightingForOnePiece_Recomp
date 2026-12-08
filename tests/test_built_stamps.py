"""The built stamps: after an update, the game is built again (RecompLauncher's done file is per version)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import ffop_build


class BuiltStampTests(unittest.TestCase):
    def test_built_stamps(self):
        # A build writes built_from.ini (the launcher) and built_<version>.ini (RecompLauncher's done), and removes an
        # older version's file.
        with tempfile.TemporaryDirectory() as game:
            Path(game, 'built_0.0.1.ini').write_text('version = 0.0.1\n', encoding='utf-8')
            ffop_build.Build.write_built_from(SimpleNamespace(game=game))
            self.assertEqual(sorted(os.listdir(game)), sorted(['built_from.ini', ffop_build.built_stamp_name()]))
            self.assertRegex(ffop_build.built_stamp_name(), r'^built_[\w.\-]+\.ini$')

    def test_release_stamp_replaces_older_version(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as game:
            Path(root, 'release.ini').write_text('version = 1.2.3\ncommit = abc\n', encoding='utf-8')
            for name in ('built_1.2.2.ini', 'built_dev.ini', 'built_notes.ini'):
                Path(game, name).write_text('x\n', encoding='utf-8')
            old_root = ffop_build.ROOT
            ffop_build.ROOT = root
            try:
                self.assertEqual(ffop_build.built_stamp_name(), 'built_1.2.3.ini')
                ffop_build.Build.write_built_from(SimpleNamespace(game=game))
            finally:
                ffop_build.ROOT = old_root
            self.assertEqual(sorted(os.listdir(game)),
                             ['built_1.2.3.ini', 'built_dev.ini', 'built_from.ini', 'built_notes.ini'])
            def body(name):
                return [line for line in Path(game, name).read_text(encoding='utf-8').splitlines() if not line.startswith('#')]
            self.assertEqual(body('built_1.2.3.ini'), body('built_from.ini'))


if __name__ == '__main__':
    unittest.main()
