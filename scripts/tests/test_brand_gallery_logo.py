import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))

from brand_gallery_logo import apply_logo_checks
from enhanced_main_graphics import ENHANCED_SLOTS


class LogoReviewTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)

        # Existing example bytes exercise file binding only. Visual review is a separate step.
        def fixture(name, asset):
            data = (ROOT / 'assets/branding' / asset).read_bytes()
            (self.directory / name).write_bytes(data)
            return {'path': name, 'sha256': hashlib.sha256(data).hexdigest()}

        master = fixture('master.svg', 'library/features/audio.svg')
        self.product = {
            'virtualId': 'VL-TEST', 'brand': 'Example', 'computerType': 'classic-laptop',
            'oemLogo': dict(master, brand='Example', status='verified'),
            'slots': {'PT01.png': {'oemLogoPlacement': 'FEATURE_HEADER'}, ENHANCED_SLOTS[1]: {}},
        }
        self.side = dict(fixture('side.png', 'windows-11-pro-lockup.png'), brand='Example',
                         placement='FEATURE_HEADER', addedCount=1, visible=True, logoSha256=master['sha256'])
        self.angle = {**self.side, **fixture('angle.png', 'library/microsoft-office-suite-logo.png'),
                      'placement': 'LCD'}
        self.review = {'virtualId': 'VL-TEST', 'slots': {'PT01.png': self.side, ENHANCED_SLOTS[1]: self.angle}}

    def check_slots(self):
        slots = [{'slot': name, 'checks': [], 'blockers': [], 'status': 'PLANNED', 'graphicsPlan': {}}
                 for name in self.product['slots']]
        apply_logo_checks(self.product, slots, self.directory, self.review)
        return [row['oemLogo']['reviewStatus'] for row in slots]

    def test_each_review_binds_brand_position_visibility_count_and_files(self):
        self.assertEqual(self.check_slots(), ['PASSED', 'PASSED'])
        for change in ({'placement': 'SAFE_AREA'}, {'brand': 'Intel'}, {'visible': False},
                       {'addedCount': 0}, {'addedCount': 2}, {'addedCount': True},
                       {'logoSha256': '0' * 64}, {'sha256': '0' * 64}, {'path': 'absent.png'}):
            with self.subTest(change=change):
                self.review['slots'][ENHANCED_SLOTS[1]] = {**self.angle, **change}
                self.assertEqual(self.check_slots(), ['PASSED', 'REVIEW_REQUIRED'])
        self.review['slots'][ENHANCED_SLOTS[1]] = self.angle
        (self.directory / 'side.png').write_bytes(b'new bytes after review')
        self.assertEqual(self.check_slots(), ['REVIEW_REQUIRED', 'PASSED'])

    def test_cannot_reuse_one_final_file_or_another_products_review(self):
        self.review['slots'][ENHANCED_SLOTS[1]] = dict(self.side, placement='LCD')
        self.assertEqual(self.check_slots(), ['REVIEW_REQUIRED', 'REVIEW_REQUIRED'])
        self.review['virtualId'] = 'VL-OTHER'
        with self.assertRaisesRegex(ValueError, 'virtualId'):
            self.check_slots()

    def test_cli_rejects_missing_review_and_accepts_reviewed_partial_run(self):
        self.product.update(model='Sample', category='gaming', configurationScope='factory',
                            selectedSlots=['PT01.png'], productSources={},
                            variationScope=dict(description='Shared chassis', evidence='Photo', status='verified'),
                            facts={'feature': dict(text='Audio', source='Specs', status='verified',
                                                   scope='shared', galleryUse='shared-feature')})
        del self.product['slots'][ENHANCED_SLOTS[1]]
        self.product['slots']['PT01.png'].update(
            role='feature', title='Audio', method='compose', goal='Demo', checks=['Verify'],
            factIds=['feature'], productSourceIds=[], referenceUse='Layout', referenceFallback='Photo', onImageText=[])
        brief = self.directory / 'brief.json'
        brief.write_text(json.dumps(self.product), encoding='utf-8')
        review = self.directory / 'review.json'
        for records, code, expected in [({}, 1, 'REVIEW_REQUIRED'), ({'PT01.png': self.side}, 0, 'PASSED')]:
            review.write_text(json.dumps({'virtualId': 'VL-TEST', 'slots': records}), encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(ROOT / 'scripts/listing_gallery_plan.py'),
                                     '--brief', str(brief), '--logo-review', str(review)],
                                    capture_output=True, encoding='utf-8')
            self.assertEqual(result.returncode, code, result.stderr)
            if code:
                self.assertIn('PT01.png', result.stderr)
            row = json.loads(result.stdout)['slots'][0]
            self.assertEqual(row['oemLogo']['reviewStatus'], expected)


if __name__ == '__main__':
    unittest.main()
