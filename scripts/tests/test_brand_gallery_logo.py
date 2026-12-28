import hashlib
import json
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))

from brand_gallery_logo import apply_logo_checks, plan_brand_deliveries
from enhanced_main_graphics import ENHANCED_SLOTS
from listing_image_reference import HEADERS, SPREADSHEET_ID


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
            'slots': {'PT01.png': {'oemLogoPlacement': 'FEATURE_HEADER'}, ENHANCED_SLOTS[1]: {
                'oemLogoDesign': {'role': 'Lead into the feature labels',
                                  'composition': 'Follow the diagonal edge of the light beside the product name.'}
            }},
        }
        self.side = dict(fixture('side.png', 'windows-11-pro-lockup.png'), brand='Example',
                         placement='FEATURE_HEADER', addedCount=1, visible=True, logoSha256=master['sha256'])
        self.angle = {**self.side, **fixture('angle.png', 'library/microsoft-office-suite-logo.png'),
                      'placement': 'LCD', 'designIntegrated': True, 'noDarkBacking': True,
                      'integrationEvidence': 'The diagonal highlight continues through the letters to the title.'}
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
        self.review['slots'][ENHANCED_SLOTS[1]] = dict(self.angle, path=self.side['path'], sha256=self.side['sha256'])
        self.assertEqual(self.check_slots(), ['REVIEW_REQUIRED', 'REVIEW_REQUIRED'])
        self.review['virtualId'] = 'VL-OTHER'
        with self.assertRaisesRegex(ValueError, 'virtualId'):
            self.check_slots()

    def test_originals_are_verified_before_releasing_separate_copies(self):
        def delivery():
            rows = [dict(slot=key, status='PLANNED', checks=[], blockers=[], graphicsPlan={})
                    for key in self.product['slots']]
            plan = dict(slots=rows, deliveryFolder='02_IMAGES/brand')
            plan_brand_deliveries(plan, self.product, self.directory, self.review)
            return plan['withLogo']

        self.assertEqual(delivery()['status'], 'WAITING_FOR_BASE')
        sources = self.review['baseGallery'] = {}
        for key, record in self.review['slots'].items():
            self.assertEqual(delivery()['status'], 'REVIEW_REQUIRED')
            name = 'VL-TEST_BRAND_PT01_OPTION-A.png' if key == 'PT01.png' else 'angle-original.png'
            # An already compliant original may have identical bytes, but must have its own file.
            (self.directory / name).write_bytes((self.directory / record['path']).read_bytes())
            sources[key] = dict(path=name, sha256=record['sha256'], approved=True)
        self.assertEqual(delivery()['status'], 'READY_FOR_UPLOAD')
        self.assertEqual(delivery()['items'][0]['outputFileName'], 'VL-TEST_BRAND_PT01_OPTION-A_WITH-LOGO.png')
        self.assertNotIn('backgroundRule', delivery()['items'][0])
        self.angle['noDarkBacking'] = False
        self.assertEqual(delivery()['status'], 'REVIEW_REQUIRED')
        self.angle['noDarkBacking'] = True
        base = sources['PT01.png']
        for change in ({'approved': False}, {'approved': 1}, {'path': './side.png'},
                       {'path': 'missing.png'}, {'sha256': 'f' * 64}, sources[ENHANCED_SLOTS[1]]):
            with self.subTest(change=change):
                sources['PT01.png'] = {**base, **change}
                self.assertEqual(delivery()['status'], 'REVIEW_REQUIRED')
        sources['PT01.png'] = base
        (self.directory / base['path']).write_bytes(b'base image changed')
        self.assertEqual(delivery()['status'], 'REVIEW_REQUIRED')

    def test_visible_angle_logo_needs_a_design_and_a_visual_observation(self):
        slot = ENHANCED_SLOTS[1]
        for field in ('designIntegrated', 'noDarkBacking', 'integrationEvidence'):
            record = self.angle.copy()
            del record[field]
            self.review['slots'][slot] = record
            self.assertEqual(self.check_slots(), ['PASSED', 'REVIEW_REQUIRED'])
        for change in ({'designIntegrated': False}, {'designIntegrated': 'true'}, {'designIntegrated': 1},
                       {'noDarkBacking': False}, {'noDarkBacking': 'true'}, {'noDarkBacking': 1},
                       {'integrationEvidence': True}, {'integrationEvidence': '  '}, {'integrationEvidence': 'PASS'},
                       {'integrationEvidence': '可见'}, {'integrationEvidence': 'Logo 清晰可见。'}):
            with self.subTest(change=change):
                self.review['slots'][slot] = {**self.angle, **change}
                self.assertEqual(self.check_slots(), ['PASSED', 'REVIEW_REQUIRED'])

        self.review['slots'][slot] = self.angle
        self.assertEqual(self.check_slots(), ['PASSED', 'PASSED'])
        for design in (None, 'LCD', {}, {'role': 'Header'}, {'role': 'Brand identity', 'composition': ' '}):
            with self.subTest(design=design):
                self.product['slots'][slot]['oemLogoDesign'] = design
                self.assertEqual(self.check_slots(), ['PASSED', 'REVIEW_REQUIRED'])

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
        index_row = ['B0EXAMPLE1-01', 'gaming', 'Classic Laptop', 'Example', '', 'Audio', 'Gray', 'Layout',
                     'https://drive.google.com/file/d/fictional-file/view', 'https://www.amazon.com/dp/B0EXAMPLE1',
                     '1000 × 1000', 'PT01.png', 'B0EXAMPLE1-01', 'a' * 64]
        data = {'spreadsheetId': SPREADSHEET_ID, 'readAt': datetime.now(timezone.utc).isoformat(),
                'gridRows': 1000, 'valueRanges': [{'range': "'图片索引'!A4:N1000", 'values': [HEADERS, index_row]}]}
        original = {'path': self.angle['path'], 'sha256': self.angle['sha256'], 'approved': True}
        complete = {'PT01.png': original}
        for records, originals, code, expected, status in [
            ({}, None, 1, 'REVIEW_REQUIRED', 'WAITING_FOR_BASE'),
            ({'PT01.png': self.side}, None, 0, 'PASSED', 'WAITING_FOR_BASE'),
            ({'PT01.png': self.side}, {}, 1, 'PASSED', 'REVIEW_REQUIRED'),
            ({'PT01.png': self.side}, complete, 0, 'PASSED', 'READY_FOR_UPLOAD'),
        ]:
            payload = {'virtualId': 'VL-TEST', 'slots': records}
            if originals is not None:
                payload['baseGallery'] = originals
            review.write_text(json.dumps(payload), encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(ROOT / 'scripts/listing_gallery_plan.py'),
                                     '--brief', str(brief), '--logo-review', str(review), '--index-stdin'],
                                    input=json.dumps(data), capture_output=True, encoding='utf-8')
            self.assertEqual(result.returncode, code, result.stderr)
            if code:
                self.assertIn('PT01.png', result.stderr)
            plan = json.loads(result.stdout)
            self.assertEqual(plan['withLogo']['status'], status)
            row = plan['slots'][0]
            self.assertEqual(row['references']['selected']['id'], index_row[0])
            self.assertEqual(row['oemLogo']['reviewStatus'], expected)


if __name__ == '__main__':
    unittest.main()
