"""Exercise both access paths without Google credentials or network access."""
import io
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import listing_image_reference as lib
from listing_gallery_plan import lookup_references


def row(number, *, original=None, brand='HP'):
    asset = original or number
    asin = f'B0REF{number:05d}'
    url = f'https://drive.google.com/file/d/1exampleImageReferenceFile{asset:07d}/view'
    return [f'{asin}-01', 'business', 'Classic Laptop', brand, '', '键盘', '银灰', '俯拍键区',
            f'=HYPERLINK("{url}","打开图片")', f'https://www.amazon.com/gp/aw/d/{asin}',
            '1500 × 1500', 'PT01.png, PT07.png', f'B0REF{asset:05d}-01', f'{asset:064x}']


def payload(*rows):
    return {'spreadsheetId': lib.SPREADSHEET_ID, 'gridRows': 1000,
            'readAt': datetime.now(timezone.utc).isoformat(),
            'valueRanges': [{'range': "'图片索引'!A4:N1000", 'values': [list(lib.HEADERS), *rows]}]}


class DriveIndexTest(unittest.TestCase):
    @patch.object(lib, 'HTTPSConnection')
    @patch.dict(os.environ, GOOGLE_SHEETS_ACCESS_TOKEN='test-token')
    def test_live_read_repeated_for_every_run(self, connect):
        connection = connect.return_value
        response = connection.getresponse.return_value
        response.status = 200
        for n in (1, 2):
            data = payload(row(n))
            response.read.return_value = json.dumps({
                'spreadsheetId': data['spreadsheetId'], 'valueRanges': data['valueRanges'],
            }).encode()
            index = lib.load_index()
            self.assertEqual(index['entries'][0]['id'], row(n)[0])
            self.assertIn(lib.SPREADSHEET_ID, index['driveIndex'])
            self.assertTrue(index['readAt'])
        self.assertEqual(connect.call_args.args[0], 'sheets.googleapis.com')
        self.assertEqual(connection.request.call_count, 2)
        args, kwargs = connection.request.call_args
        self.assertEqual(args[0], 'GET')
        self.assertIn(f'/spreadsheets/{lib.SPREADSHEET_ID}/values:batchGet', args[1])
        self.assertIn('valueRenderOption=FORMULA', args[1])
        self.assertNotIn('test-token', args[1])
        self.assertEqual(kwargs['headers']['Authorization'], 'Bearer test-token')

    @patch.object(lib, 'HTTPSConnection')
    @patch.dict(os.environ, clear=True)
    def test_no_fallback_or_secret_disclosure(self, connect):
        with self.assertRaises(ValueError):
            lib.load_index()
        connect.assert_not_called()
        os.environ['GOOGLE_SHEETS_ACCESS_TOKEN'] = 'private-test-token'
        response = connect.return_value.getresponse.return_value
        for status in (302, 403, 200):
            response.status = status
            response.read.return_value = b'private-test-token'
            with self.subTest(status=status), self.assertRaises(ValueError) as error:
                lib.load_index()
            self.assertNotIn('private-test-token', str(error.exception))

    def test_connector_rows_keep_sources_but_plan_ranks_before_deduplication(self):
        reuse = row(2, original=1, brand='ASUS')
        reuse[4] = 'Dell'
        data = payload(row(1), reuse, row(3, brand='Dell'), row(4))
        with patch.object(sys, 'stdin', io.StringIO(json.dumps(data))):
            index = lib.load_index(index_stdin=True)
        matches = lib.find_references(index, 'business', 'PT07.png', brand='Dell',
                                      computer_type='classic-laptop')
        self.assertEqual(len(matches), 4)
        self.assertEqual(matches[0]['canonicalReferenceId'], row(1)[0])
        self.assertEqual(matches[0]['sourcePage'], reuse[9])
        self.assertEqual(matches[0]['targetSlots'], ['PT01.png', 'PT07.png'])
        self.assertTrue(matches[0]['imageUrl'].startswith('https://drive.google.com/'))
        product = {'brand': 'Dell', 'category': 'business', 'computerType': 'classic-laptop'}
        plan = lookup_references(index, product, 'PT07.png',
                                 {'referenceUse': 'pose', 'referenceFallback': 'original'})
        self.assertEqual(plan['selected']['id'], reuse[0])
        self.assertEqual([x['id'] for x in plan['alternatives']], [row(3)[0], row(4)[0]])

    def test_wrong_stale_partial_or_empty_index_is_an_error(self):
        old = datetime.now(timezone.utc) - timedelta(minutes=6)
        partial = payload(row(1))
        partial['valueRanges'][0]['range'] = "'图片索引'!A4:N500"
        for data in (dict(payload(row(1)), readAt=old.isoformat()),
                     dict(payload(row(1)), spreadsheetId='other'),
                     partial, payload(), payload(row(1), row(1)), payload(row(1)[:-1]),
                     payload(row(2, original=1))):
            with self.subTest(data=data), self.assertRaises(ValueError):
                lib.parse_index(data)

    def test_bad_slot_link_or_checksum_is_an_error(self):
        for column, value in ((8, '打开图片'), (11, 'PT99.png'), (13, 'not-a-checksum')):
            bad = row(1)
            bad[column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                lib.parse_index(payload(bad))


if __name__ == '__main__':
    unittest.main()
