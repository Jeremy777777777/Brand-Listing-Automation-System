import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from listing_gallery_plan import build_plan, lookup_references


def reference(id, slot, notes, brand='HP'):
    return {'id': id, 'designCategory': 'business', 'computerType': '2-in-1-laptop',
            'targetSlots': [slot], 'theme': notes, 'reuse': notes, 'sourceBrand': brand,
            'recommendedBrands': [brand], 'imageUrl': 'https://example.test/image',
            'sourcePage': 'https://example.test/article'}


def brief(scope, slot, **kwargs):
    row = {'role': 'feature', 'title': 'title', 'goal': 'goal', 'method': 'compose',
           'referenceUse': 'layout', 'referenceFallback': 'use exact product view',
           'checks': ['verify physical feature'], 'factIds': ['sku'], 'productSourceIds': []}
    row.update(kwargs)
    return {'virtualId': 'VL-TEST', 'brand': 'HP', 'model': 'model', 'category': 'business',
            'computerType': '2-in-1-laptop', 'configurationScope': scope, 'selectedSlots': [slot],
            'slots': {slot: row}, 'configurationFactIds': ['sku'], 'productSources': {},
            'facts': {'sku': {'text': 'exact product', 'source': 'ERP', 'status': 'verified', 'scope': 'shared'}}}


def policy(scope, scopes, roles=None):
    return {'project': 'Example', 'deliveryFolder': '02_IMAGES/example',
            'configurations': {scope: {'allowedFactScopes': scopes, 'fixedRoles': roles or {}}}}


class GalleryPlanTest(unittest.TestCase):
    def test_main_hinge_and_visual_relevance_before_brand(self):
        slot = 'MAIN-ENHANCED-FRONT-CANDIDATE.png'
        catalog = {'entries': [reference('flat-keyboard', slot, '键盘 正面'),
                               reference('tent', slot, '帐篷 正面', 'Lenovo')]}
        product = brief('seller', slot)
        product['hinge'] = '360'
        result = lookup_references(catalog, product, slot,
                                   {'referenceUse': 'pose', 'referenceFallback': 'exact model',
                                    'referenceTerms': ['正面']})
        self.assertEqual(result['selected']['id'], 'tent')
        self.assertEqual(result['selected']['useFor'], 'pose')
        self.assertEqual(result['eligibleMatches'], 1)

    def test_brand_flexible_slot_can_search_by_topic(self):
        catalog = {'entries': [reference('video', 'PT07.png', '视频会议 镜头特写')]}
        product = brief('factory', 'PT05.png', referenceSlots=['PT07.png'],
                        referenceTerms=['镜头特写'])
        result = build_plan(catalog, product, policy('factory', ['shared', 'factory']))
        self.assertEqual(result['slots'][0]['slot'], 'PT05.png')
        self.assertEqual(result['slots'][0]['references']['selected']['id'], 'video')

    def test_missing_reference_does_not_replace_product_evidence(self):
        product = brief('factory', 'MAIN-STRICT.jpg', role='strict')
        result = build_plan({'entries': []}, product, policy('factory', ['shared', 'factory']))['slots'][0]
        self.assertIsNone(result['references']['selected'])
        self.assertEqual(result['references']['fallback'], 'use exact product view')
        self.assertEqual(result['status'], 'REVIEW_REQUIRED')

    def test_configuration_and_customization_slot_are_enforced(self):
        brand = brief('factory', 'PT05.png')
        brand['facts']['sku']['scope'] = 'sold'
        with self.assertRaisesRegex(ValueError, 'does not belong'):
            build_plan({'entries': []}, brand, policy('factory', ['shared', 'factory']))
        custom = brief('seller', 'PT05.png', role='customization-options', referenceSlots=['PT07.png'])
        with self.assertRaisesRegex(ValueError, 'alternate reference slots'):
            build_plan({'entries': []}, custom,
                       policy('seller', ['shared', 'sold'], {'PT05.png': 'customization-options'}))


if __name__ == '__main__':
    unittest.main()
