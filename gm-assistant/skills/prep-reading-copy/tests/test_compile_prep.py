"""Behavior checks for assembly and source preservation; no campaign fixtures."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    'compile_prep', Path(__file__).parents[1] / 'scripts' / 'compile_prep.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CompilationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / 'selection.json'
        self.output = self.root / 'reading' / 'all.md'
        self.body = '# Repeated title\r\n\r\n**[RULED]** Stéphane\r\n'
        (self.root / 'a.md').write_bytes(self.body.encode())
        (self.root / 'b.md').write_text('# Repeated title\n\nSecond source')

    def select(self, *paths):
        self.manifest.write_text(json.dumps({
            'version': 1, 'title': 'Test prep', 'sections': [
                {'title': 'Scenes', 'files': [{'path': p} for p in paths]}]}))

    def compile(self, force=False):
        return MODULE.compile_copy(self.manifest, self.root, self.output, force)

    def test_order_complete_body_and_sources_unchanged(self):
        self.select('b.md', 'a.md')
        before = (self.root / 'a.md').read_bytes()
        self.assertEqual(self.compile(), 2)
        result = self.output.read_bytes().decode()
        self.assertIn(self.body, result)
        self.assertLess(result.index('Second source'), result.index(self.body))
        self.assertIn('id="prep-file-1"', result)
        self.assertIn('id="prep-file-2"', result)
        self.assertEqual((self.root / 'a.md').read_bytes(), before)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.compile()
        self.compile(force=True)
        self.assertEqual(self.output.read_bytes().decode(), result)

    def test_invalid_selection_leaves_existing_output_intact(self):
        self.output.parent.mkdir()
        self.output.write_text('prior output')
        for files in [('a.md', 'missing.md'), ('a.md', './a.md')]:
            with self.subTest(files=files):
                self.select(*files)
                with self.assertRaises((ValueError, OSError)):
                    self.compile(force=True)
                self.assertEqual(self.output.read_text(), 'prior output')

    def test_root_escape_and_source_overwrite_rejected(self):
        (self.root / 'escape.md').symlink_to(self.root.parent)
        self.select('escape.md')
        with self.assertRaisesRegex(ValueError, 'escapes root'):
            self.compile()
        self.select('a.md')
        self.output = self.root / 'a.md'
        with self.assertRaisesRegex(ValueError, 'must not overwrite'):
            self.compile(force=True)
        self.output = self.manifest
        with self.assertRaisesRegex(ValueError, 'must not overwrite'):
            self.compile(force=True)

    def test_images_attachments_and_code_fences(self):
        (self.root / 'map #1.png').write_bytes(b'image fixture')
        (self.root / 'handout.pdf').write_bytes(b'attachment fixture')
        (self.root / 'adapter.py').write_text('print("````")')
        self.select('map #1.png', 'handout.pdf', 'adapter.py')
        self.compile()
        result = self.output.read_text()
        self.assertIn('../map%20%231.png', result)
        self.assertIn('![map #1]', result)
        self.assertIn('Open attachment: handout.pdf', result)
        self.assertIn('`````python\nprint("````")\n`````', result)


if __name__ == '__main__':
    unittest.main()
