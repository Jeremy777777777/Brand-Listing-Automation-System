import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from amazon_template_rules import check_plan


class BrandOperatingSystemTest(unittest.TestCase):
    def test_applies_fixed_pro_to_missing_and_blank_os_without_mutating_input(self):
        fields = {'DC8': {'field_key': 'operating_system[marketplace_id=ATVPDKIKX0DER]#1.value',
                          'label': 'Operating System', 'filled_by': 'assistant',
                          'required_by_workflow': True, 'max_characters': None,
                          'options': ['Windows 11 Pro', 'Windows 11 Home'], 'option_source': 'Template dropdown',
                          'validation_types': ['list'], 'definition_match': 'exact', 'definition': {}}}
        template = {'fields': fields, 'note_row': 9}
        address = 'DC8'
        for values in ({}, {address: None}, {address: ''}, {address: '  '}):
            with self.subTest(values=values):
                original = dict(values)
                report = check_plan(template, {'values': values})
                self.assertEqual(report['defaults_applied'], {address: 'Windows 11 Pro'})
                self.assertFalse(any(error.startswith(address) for error in report['errors']))
                self.assertEqual(values, original)

        report = check_plan(template, {'values': {address: 'Windows 11 Home'}})
        self.assertEqual(report['defaults_applied'], {})
        self.assertTrue(any('require Windows 11 Pro' in error for error in report['errors']))


if __name__ == '__main__':
    unittest.main()
