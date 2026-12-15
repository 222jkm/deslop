"""Regression tests for read-only scanning, masking, coverage, and input errors."""

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'scan.py'
SPEC = importlib.util.spec_from_file_location('scan', SCRIPT)
SCAN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCAN)


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='deslop-test-')
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def scan_text(self, text):
        path = self.root / 'sample.md'
        path.write_text(text, encoding='utf-8')
        before = hashlib.sha256(path.read_bytes()).digest()
        result = SCAN.scan(path)
        self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), before)
        return result

    def test_rhetorical_candidates(self):
        for text, rule in [
            ('Not just a list, but a workspace.', 'L04'),
            ("This isn't a list.\nIt's a workspace.", 'L04'),
            ('This is not a list.\nIt is a workspace.', 'L04'),
            ('Grouping does not imply wisdom.', 'L05'),
            ('The architecture invites failure.', 'L11'),
            ('The letter sits on the computer.', 'L11'),
        ]:
            with self.subTest(text=text):
                self.assertIn(rule, {f['rule'] for f in self.scan_text(text)['findings']})

    def test_factual_negation_is_candidate_for_judgment(self):
        result = self.scan_text('A valid signature does not establish safety.')
        self.assertIn('L05', {f['rule'] for f in result['findings']})

    def test_literal_domain_language(self):
        result = self.scan_text('The server rejects expired tokens. We used robust regression. The pump moves water.')
        self.assertEqual(result['findings'], [])
        self.assertIn('No quality verdict', result['coverage'])

    def test_code_excluded_prose_retained(self):
        result = self.scan_text('```python\ns = "no fluff"\n```\n`no fuss`\nNo guessing.\n~~~\nno fluff\n~~~')
        self.assertEqual([(f['line'], f['match']) for f in result['findings']], [(5, 'No guessing')])

    def test_longer_closing_fence_and_inline_delimiters(self):
        result = self.scan_text('````\nno fluff\n`````\n``code ` no fuss``\nNo compromise.')
        self.assertEqual([f['line'] for f in result['findings']], [5])

    def test_unclosed_fence_reports_coverage(self):
        result = self.scan_text('```\nNo fluff.')
        self.assertTrue(result['warnings'])
        self.assertEqual(result['findings'], [])

    def test_inline_code_cannot_cross_paragraphs(self):
        result = self.scan_text('An unmatched ` delimiter.\n\nNo fuss.\n\nAnother ` delimiter.')
        self.assertEqual([(f['line'], f['match']) for f in result['findings']], [(3, 'No fuss')])

    def test_inline_code_can_cross_single_newline(self):
        result = self.scan_text('`code\nNo fuss.`\nNo guessing.')
        self.assertEqual([(f['line'], f['match']) for f in result['findings']], [(3, 'No guessing')])

    def test_locations_unicode_crlf(self):
        path = self.root / 'unicode.txt'
        path.write_bytes('é\r\n  No fluff.\r\n'.encode('utf-8'))
        result = SCAN.scan(path)
        self.assertEqual((result['findings'][0]['line'], result['findings'][0]['column']), (2, 3))

    def test_cli_mixed_inputs(self):
        good = self.root / 'good.md'
        good.write_text('No fuss.')
        result = subprocess.run([sys.executable, str(SCRIPT), str(good), str(self.root/'missing.txt'), '--json'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual([r['status'] for r in json.loads(result.stdout)['results']], ['scanned', 'error'])

    def test_cli_rejects_invalid_inputs(self):
        for name, data in [('binary.pdf', b'%PDF'), ('bad.txt', b'\xff'), ('nul.txt', b'a\x00b')]:
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(data)
                result = subprocess.run([sys.executable, str(SCRIPT), str(path), '--json'], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(json.loads(result.stdout)['results'][0]['status'], 'error')


if __name__ == '__main__':
    unittest.main()
