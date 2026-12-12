import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from al_nipt_validation_claim_audit.audit import audit, claims, evidence, prose
from al_nipt_validation_claim_audit.phrases import NIPTVALIDATION, NONIPTVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((NIPTVALIDATION, 50), (NONIPTVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in NIPTVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NONIPTVALIDATION:
            self.assertTrue(any(p in phrase for p in NIPTVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate nipt and no nipt validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate nipt\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.al.nipt import validate\nvalidate(x)', 'from stdnum.al.nipt import is_valid as v\nv(x)', 'import stdnum.al.nipt as c\nc.validate(x)', 'from stdnum.al import nipt\nnipt.is_valid(x)', 'import stdnum\nstdnum.al.nipt.validate(x)', 'from stdnum import al\nal.nipt.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.al.nipt import validate', 'from stdnum.al.nipt import compact\ncompact(x)', 'from stdnum.al.nipt import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.al.nipt as c\nc = object()\nc.validate(x)', 'from stdnum.al import vsk\nvsk.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'al_nipt_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate nipt')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-al-nipt-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.al.nipt import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.al.nipt import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no nipt validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-al-nipt-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/is-nipt-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.al import nipt
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidComponent, InvalidLength
        for value in ('J91402501L', 'AL J 91402501 L', 'K22218003V', 'j91402501l', 'ALJ91402501L', '(AL)J91402501L', 'A00000000A', 'M91402501Z'):
            self.assertTrue(nipt.is_valid(value), value)
            self.assertEqual(nipt.validate(value), nipt.compact(value))
        for value, exc in (('', InvalidLength), ('J91402501', InvalidLength), ('J91402501LL', InvalidLength), ('(AL) J 91402501', InvalidLength), ('J-91402501-L', InvalidLength), ('Z 22218003 V', InvalidFormat), ('N91402501L', InvalidFormat), ('J9140250AL', InvalidFormat)):
            with self.subTest(value=value), self.assertRaises(exc):
                nipt.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'InvalidComponent', 'InvalidChecksum'):
            self.assertTrue(hasattr(nipt, name))
        self.assertIs(nipt.InvalidComponent, InvalidComponent)
        self.assertIs(nipt.InvalidChecksum, InvalidChecksum)
        for name in ('format', 'calc_check_digit', 'checksum'):
            self.assertFalse(hasattr(nipt, name))
        self.assertEqual(nipt.compact('AL J 91402501 L'), 'J91402501L')

    def test_no_old_identifiers(self):
        for path in ROOT.rglob('*'):
            if path.is_file() and path.suffix not in ('.pyc',) and '__pycache__' not in path.parts:
                text = path.read_text().lower()
                self.assertNotIn('ni' + 'fp', text, str(path))
                self.assertNotIn('gui' + 'nea', text, str(path))

if __name__ == '__main__':
    unittest.main()
