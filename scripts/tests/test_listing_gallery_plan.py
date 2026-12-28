import hashlib
import json
import sys
import unittest
from base64 import b64decode
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from listing_gallery_plan import LISTING_INDEX, build_plan, lookup_references
from enhanced_main_graphics import ENHANCED_SLOTS, plan_graphics


CENTERED_LOGO = {'role': 'Make the brand the focal point of the display.',
                 'composition': 'Frame the logo with the curves of the orange petals above the badge row.'}
INLINE_LOGO = {'role': 'Identify the computer alongside its feature labels.',
               'composition': 'Align a small logo with the first label in the quiet lavender area on the left.'}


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


def gift_png(left, top, right, bottom):
    """Two separate test rectangles with known combined bounds on a white 1000 px square."""
    from PIL import Image
    image = Image.new('RGB', (1000, 1000), 'white')
    image.paste('black', (left, top, right - 70, bottom - 200))
    image.paste('navy', (right - 240, bottom - 180, right, bottom))
    buffer = BytesIO()
    image.save(buffer, 'PNG')
    return buffer.getvalue()


class GalleryPlanTest(unittest.TestCase):
    def _assert_logo_sources(self, plan, sources):
        delivery = plan['withLogo']
        self.assertIs(plan['baseGallery']['addOemLogo'], False)
        self.assertEqual(delivery['dependsOn'], 'baseGallery')
        self.assertIs(delivery['preserveOriginals'], True)
        self.assertEqual(delivery['deliveryFolder'], '02_IMAGES/brand/with logo')
        self.assertEqual(delivery['status'], 'WAITING_FOR_BASE' if sources else 'NOT_APPLICABLE')
        items = delivery['items']
        self.assertCountEqual([item['reviewKey'] for item in items], sources)
        self.assertEqual(len({item['outputFileName'] for item in items}), len(items))
        for item in items:
            self.assertEqual(item['sourceFolder'], sources[item['reviewKey']])
            self.assertTrue(item['outputFileName'].endswith('_WITH-LOGO.png'))
            self.assertIn('reviewStatus', item)

    def _logo_asset(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # A tiny PNG stand-in for testing the local file and checksum contract.
        path = Path(folder.name) / 'hp.png'
        path.write_bytes(b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk'
                                   '+A8AAQUBAScY42YAAAAASUVORK5CYII='))
        return {'brand': 'HP', 'status': 'verified', 'path': str(path),
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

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

    def test_brand_gaming_uses_index_and_front_colors_for_an_unmatched_angle(self):
        product, rules, registry = self._gift_inputs(stylus=True)
        product['category'] = 'gaming'
        front, angle = ENHANCED_SLOTS
        product['selectedSlots'].append(angle)
        product['slots'][angle] = brief('factory', angle, role='enhanced-angle', factIds=['display'],
                                        onImageText=[], graphicLayout='LCD')['slots'][angle]
        for slot in ENHANCED_SLOTS:
            product['slots'][slot]['oemLogoDesign'] = {
                'role': 'Identify the brand at the end of the racing line.',
                'composition': 'Let the blue light trails lead to the logo above the feature icons.',
            }
        product['enhancedSellingPoints'] = [dict(id='touch', label='Touch', feature='touchscreen',
                                                factIds=['display'], assetKinds=['FEATURE_ICON'], shortText='Touch')]
        product['slots'][front]['referenceTerms'] = ['光轨']
        product['slots'][angle]['referenceFallback'] = '主图风格图库'
        gaming = dict(reference('racing', front, '赛车光轨'), designCategory='gaming', palette='蓝紫')
        catalog = {'library': 'LISTING_IMAGE_REFERENCE_LIBRARY', 'driveIndex': LISTING_INDEX,
                   'entries': [reference('business', front, '光轨'), dict(gaming, id='other', theme='', reuse=''),
                               gaming]}
        first, second = build_plan(catalog, product, rules, registry)['slots']
        self.assertEqual(first['references']['selected']['id'], 'racing')
        self.assertEqual(first['references']['selected']['palette'], '蓝紫')
        self.assertEqual(first['graphicsPlan']['oemLogo']['placement'], 'LCD')
        self.assertIsNone(second['references']['selected'])
        self.assertEqual(second['references']['frontStyle']['id'], 'racing')
        self.assertNotIn('主图风格图库', second['references']['fallback'])
        self.assertEqual(second['status'], 'REVIEW_REQUIRED')  # No verified angle photograph.
        catalog['entries'].append(dict(gaming, id='angle', targetSlots=[angle]))
        actual = build_plan(catalog, product, rules, registry)['slots'][1]['references']
        self.assertEqual(actual['selected']['id'], 'angle')
        self.assertNotIn('frontStyle', actual)

    def test_gaming_never_falls_back_to_wallpapers_or_another_computer_type(self):
        slot = 'PT08.png'
        product = brief('factory', slot, role='ports', referenceFallback='主图风格图库')
        rules = dict(policy('factory', ['shared']), project='Brand')
        catalog = {'library': 'LISTING_IMAGE_REFERENCE_LIBRARY', 'driveIndex': LISTING_INDEX,
                   'entries': [dict(reference('laptop', slot, '接口'), designCategory='gaming')]}
        product.update(computerType='tower-desktop', category='gaming')

        def plan():
            return build_plan(catalog, product, rules)['slots'][0]['references']

        self.assertIsNone(plan()['selected'])
        self.assertIn('独立创作', plan()['fallback'])
        product['category'] = 'business'
        self.assertEqual(plan()['fallback'], '主图风格图库')
        product['category'] = 'gaming'
        del product['slots'][slot]['referenceFallback']
        self.assertEqual(plan()['index'], LISTING_INDEX)
        for locator in ('80_TEMPLATES/主图风格图库/a.jpg', 'Windows Spotlight'):
            with self.subTest(locator=locator), self.assertRaisesRegex(ValueError, '主图风格图库'):
                product['slots'][slot]['method'] = locator
                plan()
        folder = 'Example_Excluded-Folder-ID'
        product['slots'][slot]['method'] = 'https://drive.google.com/drive/folders/' + folder
        with patch('listing_gallery_plan.WALLPAPER_FOLDER_SHA256', hashlib.sha256(folder.casefold().encode()).hexdigest()):
            with self.assertRaisesRegex(ValueError, '主图风格图库'):
                plan()
        catalog['driveIndex'] = 'https://example.test/other'
        with self.assertRaisesRegex(ValueError, '图片参考索引'):
            plan()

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

    def test_enhanced_slots_share_points_and_select_correct_os_graphic(self):
        def asset(id, match, purpose=None):
            return {'id': id, 'match': match, 'purpose': purpose, 'kind': 'OS_IDENTITY',
                    'status': 'AVAILABLE_ORIGINAL', 'identity': id, 'path': f'{id}.png', 'sha256': '0' * 64}

        registry = {'assets': [asset('windows', {'osFamily': 'Windows 11'}),
                               asset('pro-lockup', {'osEdition': 'Windows 11 Pro'}, 'LOCKUP'),
                               asset('pro-box', {'osEdition': 'Windows 11 Pro'}, 'GRAPHIC_PACKAGE')]}
        front, angle = ENHANCED_SLOTS
        product = brief('seller', front, role='enhanced-front', graphicLayout='front layout')
        product['slots'][angle] = brief('seller', angle, role='enhanced-angle',
                                        graphicLayout='angle layout')['slots'][angle]
        product['selectedSlots'].append(angle)
        product['facts']['sku']['graphicContext'] = {'osFamily': 'Windows 11', 'osEdition': 'Windows 11 Pro'}
        point = {'id': 'os', 'label': 'Operating system', 'factIds': ['sku'], 'assetKinds': ['OS_IDENTITY'],
                 'shortText': 'Windows 11 Pro', 'textCoveredBy': ['pro-lockup', 'pro-box'],
                 'purposeBySlot': {front: 'LOCKUP', angle: 'GRAPHIC_PACKAGE'}}
        product['enhancedSellingPoints'] = [point]
        plan = build_plan({'entries': []}, product, policy('seller', ['shared']), registry)
        rows = [slot['graphicsPlan']['sellingPoints'][0] for slot in plan['slots']]
        self.assertEqual([row['id'] for row in rows], ['os', 'os'])
        self.assertEqual([row['graphic']['id'] for row in rows], ['pro-lockup', 'pro-box'])
        self.assertEqual([row['shortText'] for row in rows], [None, None])

        fact = product['facts']['sku']
        fact['graphicContext']['osEdition'] = 'Windows 11 Home'
        point['shortText'] = 'Windows 11 Home'
        home = plan_graphics(registry, [point], [{'id': 'sku', **fact}], front, 'mini', 'on the side')
        self.assertEqual(home['placement'], 'SAFE_AREA')
        self.assertEqual(home['sellingPoints'][0]['graphic']['id'], 'windows')
        self.assertEqual(home['sellingPoints'][0]['shortText'], 'Windows 11 Home')

    def test_feature_icon_requires_evidence_and_keeps_exact_short_text(self):
        icon = {'id': 'feature-oled', 'identity': 'OLED', 'path': 'oled.svg', 'sha256': '0' * 64,
                'kind': 'FEATURE_ICON', 'status': 'AVAILABLE_ORIGINAL', 'match': {'feature': 'oled-display'}}
        spec = {'id': 'panel', 'status': 'verified', 'graphicContext': {'verifiedFeatures': ['oled-display']}}
        point = {'id': 'display', 'label': 'Screen', 'factIds': ['panel'], 'assetKinds': ['FEATURE_ICON'],
                 'feature': 'oled-display', 'shortText': '16″ OLED · 1920 × 1200'}
        current = plan_graphics({'assets': [icon]}, [point], [spec], ENHANCED_SLOTS[0],
                                '2-in-1-laptop', 'in the screen')['sellingPoints'][0]
        self.assertEqual(current['graphic']['id'], 'feature-oled')
        self.assertEqual(current['shortText'], point['shortText'])
        pending = plan_graphics({'assets': [icon]}, [point], [{**spec, 'status': 'pending'}], ENHANCED_SLOTS[0],
                                '2-in-1-laptop', 'in the screen')['sellingPoints'][0]
        self.assertIsNone(pending['graphic'])
        self.assertIsNone(pending['shortText'])
        self.assertIsNotNone(pending['reason'])

    def test_strict_and_ports_have_no_enhanced_graphics(self):
        for slot, role in (('MAIN-STRICT.jpg', 'strict'), ('PT08.png', 'ports')):
            product = brief('factory', slot, role=role)
            plan = build_plan({'entries': []}, product, policy('factory', ['shared']))
            self.assertNotIn('graphicsPlan', plan['slots'][0])
            self.assertNotIn('oemLogo', plan['slots'][0])

    def test_non_brand_plan_keeps_its_existing_delivery_and_rejects_logo_review(self):
        product = brief('seller', 'PT01.png')
        rules = dict(policy('seller', ['shared']), project='Customization', deliveryFolder='02_IMAGES/customization')
        plan = build_plan({'entries': []}, product, rules)
        self.assertEqual(plan['deliveryFolder'], rules['deliveryFolder'])
        self.assertNotIn('baseGallery', plan)
        self.assertNotIn('withLogo', plan)
        self.assertNotIn('oemLogo', plan['slots'][0])
        with self.assertRaisesRegex(ValueError, 'Brand project policy'):
            build_plan({'entries': []}, product, rules, logo_review={'virtualId': product['virtualId'], 'slots': {}})

    def test_brand_logo_is_required_on_each_pt_including_screenless_and_partial_runs(self):
        root = Path(__file__).resolve().parents[2]
        rules = json.loads((root / 'assets/listing-gallery-policy.json').read_text(encoding='utf-8'))
        product = brief('factory', 'PT01.png', onImageText=[])
        product['variationScope'] = {'description': 'Same chassis', 'evidence': 'Photos', 'status': 'verified'}
        product['facts']['sku']['galleryUse'] = 'shared-feature'
        product['productSources']['ports'] = {'description': 'Ports', 'locator': 'ports.png', 'status': 'usable'}
        product['computerType'] = 'mini'
        product['oemLogo'] = self._logo_asset()
        path = Path(product['oemLogo']['path'])
        product['oemLogo']['path'] = path.name
        placements = ('BRAND_AREA', 'PRODUCT_IDENTITY', 'FEATURE_HEADER')
        product['selectedSlots'] = [f'PT{i:02}.png' for i in range(1, 9)]
        template = product['slots']['PT01.png']
        for index, slot in enumerate(product['selectedSlots']):
            product['slots'][slot] = {**template, 'oemLogoPlacement': placements[index % len(placements)]}
        product['slots']['PT08.png'].update(role='ports', productSourceIds=['ports'])

        def plan():
            return build_plan({'entries': []}, product, rules, brief_dir=path.parent)

        full = plan()
        self._assert_logo_sources(full, {key: '02_IMAGES/brand' for key in product['selectedSlots']})
        rows = full['slots']
        self.assertEqual([row['slot'] for row in rows], product['selectedSlots'])
        for row in rows:
            with self.subTest(slot=row['slot']):
                self.assertEqual(row['status'], 'PLANNED')
                self.assertIs(row['oemLogo']['required'], True)
                self.assertEqual(row['oemLogo']['brand'], 'HP')
                self.assertEqual(row['oemLogo']['placement'], product['slots'][row['slot']]['oemLogoPlacement'])
                self.assertEqual(row['oemLogo']['reviewStatus'], 'PENDING')
                self.assertTrue(any('HP' in check and 'Logo' in check for check in row['checks']))

        del product['slots']['PT02.png']['oemLogoPlacement']
        product['slots']['PT08.png']['oemLogoPlacement'] = 'LCD'
        blocked = [row['slot'] for row in plan()['slots'] if row['status'] == 'REVIEW_REQUIRED' and row['blockers']]
        self.assertEqual(blocked, ['PT02.png', 'PT08.png'])
        product['selectedSlots'] = ['PT03.png']
        product['slots'] = {'PT03.png': product['slots']['PT03.png']}
        del product['oemLogo']
        partial = plan()
        self.assertEqual(partial['slots'][0]['status'], 'REVIEW_REQUIRED')
        self._assert_logo_sources(partial, {'PT03.png': '02_IMAGES/brand'})
        self.assertEqual(partial['withLogo']['items'][0]['reviewStatus'], 'REVIEW_REQUIRED')
        self.assertEqual([(item['key'], item['status']) for item in partial['baseGallery']['items']],
                         [('PT03.png', 'PLANNED')])

    def test_brand_policy_adds_seller_software_to_both_enhanced_views(self):
        root = Path(__file__).resolve().parents[2]
        policy_path = root / 'assets' / 'listing-gallery-policy.json'
        registry_path = root / 'assets' / 'branding' / 'library' / 'asset-registry.json'
        rules = json.loads(policy_path.read_text(encoding='utf-8'))
        registry = json.loads(registry_path.read_text(encoding='utf-8'))
        front, angle = ENHANCED_SLOTS
        strict = 'MAIN-STRICT.jpg'
        product = brief('factory', front, role='enhanced-front', graphicLayout='near the lower bezel',
                        onImageText=['Backlit Keyboard', 'Windows 11 Pro'], oemLogoDesign=CENTERED_LOGO.copy())
        product['slots'][angle] = brief('factory', angle, role='enhanced-angle', oemLogoDesign=INLINE_LOGO.copy(),
                                        graphicLayout='along the right edge', onImageText=[])['slots'][angle]
        product['slots'][strict] = brief('factory', strict, role='strict',
                                         onImageText=[])['slots'][strict]
        product['selectedSlots'] = [front, angle, strict]
        product['oemLogo'] = self._logo_asset()
        product['variationScope'] = {'description': 'Same chassis', 'evidence': 'Verified shared controls',
                                     'status': 'verified'}
        product['facts']['sku'].update(galleryUse='shared-feature',
                                       graphicContext={'verifiedFeatures': ['backlit-keyboard']})
        product['facts']['original-os'] = {
            'text': 'Windows 11 Home', 'source': 'OEM specifications',
            'status': 'verified', 'scope': 'factory', 'galleryUse': 'product-evidence',
            'graphicContext': {'osEdition': 'Windows 11 Home'},
        }
        for slot in ENHANCED_SLOTS:
            product['slots'][slot]['factIds'].append('original-os')
        product['facts']['factory-cpu'] = {
            'text': 'Intel Core Ultra 7 256V', 'source': 'OEM specifications',
            'status': 'verified', 'scope': 'factory', 'galleryUse': 'product-evidence',
            'graphicContext': {'cpuBrand': 'Intel', 'cpuFamily': 'Core Ultra',
                               'cpuTier': '7', 'cpuModel': '256V'},
        }
        product['facts']['factory-gpu'] = {
            'text': 'Intel Arc 140V', 'source': 'OEM specifications',
            'status': 'verified', 'scope': 'factory', 'galleryUse': 'product-evidence',
            'graphicContext': {'gpuBrand': 'Intel', 'gpuFamily': 'Arc', 'gpuModel': '140V'},
        }
        product['productSources']['front-photo'] = {
            'description': 'Exact front view', 'locator': 'front.png', 'status': 'usable',
        }
        product['slots'][front]['factIds'].extend(['factory-cpu', 'factory-gpu'])
        product['slots'][front]['productSourceIds'].append('front-photo')
        product['slots'][strict]['productSourceIds'].append('front-photo')
        product['productSources']['angle-photo'] = {
            'description': 'Exact angle view', 'locator': 'angle.png', 'status': 'usable',
        }
        product['slots'][angle]['productSourceIds'].append('angle-photo')
        product['enhancedSellingPoints'] = [{
            'id': 'backlit', 'label': 'Backlit keyboard', 'factIds': ['sku'],
            'assetKinds': ['FEATURE_ICON'], 'feature': 'backlit-keyboard',
            'shortText': 'Backlit Keyboard',
        }]
        plan = build_plan({'entries': []}, product, rules, registry)
        slots = {slot['slot']: slot for slot in plan['slots']}
        self.assertEqual(plan['listingOperatingSystem'], 'Windows 11 Pro')
        self.assertNotIn('giftSetFront', plan)
        self.assertNotIn('giftSetInfo', plan)
        self.assertNotIn('graphicsPlan', slots[strict])
        self.assertNotIn('oemLogo', slots[strict])
        self.assertEqual(slots[strict]['status'], 'PLANNED')
        self.assertEqual(slots[strict]['onImageText'], [])
        self.assertCountEqual([item['key'] for item in plan['baseGallery']['items']], [strict, front, angle])
        self._assert_logo_sources(plan, {front: '02_IMAGES/brand/with office', angle: '02_IMAGES/brand'})
        for item in plan['withLogo']['items']:
            self.assertIn('黑印', item['backgroundRule'])
        strict_only = dict(product, selectedSlots=[strict], slots={strict: product['slots'][strict]})
        self._assert_logo_sources(build_plan({'entries': []}, strict_only, rules), {})
        product['slots'][strict]['oemLogoPlacement'] = 'LCD'
        with self.assertRaisesRegex(ValueError, strict):
            build_plan({'entries': []}, product, rules, registry)
        del product['slots'][strict]['oemLogoPlacement']
        for slot in ENHANCED_SLOTS:
            with self.subTest(slot=slot):
                row = slots[slot]
                self.assertEqual(row['status'], 'PLANNED')
                self.assertIs(row['oemLogo']['required'], True)
                self.assertEqual(row['oemLogo']['placement'], 'LCD')
                self.assertEqual(row['oemLogo']['brand'], 'HP')
                self.assertEqual(row['oemLogo']['reviewStatus'], 'PENDING')
                self.assertTrue(any('HP' in check and 'LCD' in check for check in row['checks']))
                self.assertEqual(row['graphicsPlan']['oemLogo']['placement'], 'LCD')
                self.assertEqual(row['graphicsPlan']['oemLogo']['sha256'], product['oemLogo']['sha256'])
                self.assertIn('黑印', row['graphicsPlan']['oemLogo']['backgroundRule'])
                self.assertNotIn('noDarkBacking', row['oemLogo'])
                design = CENTERED_LOGO if slot == front else INLINE_LOGO
                self.assertEqual(row['oemLogo']['design'], design)
                self.assertEqual(row['graphicsPlan']['oemLogo']['design'], design)
                points = row['graphicsPlan']['sellingPoints']
                self.assertIn('backlit', [point['id'] for point in points])
                self.assertEqual([point['graphic']['id'] for point in points[-2:]],
                                 ['windows-11-pro-approved-lockup', 'microsoft-office-suite-logo'])
                self.assertEqual([point['shortText'] for point in points[-2:]], [None, None])
                software_facts = [fact for fact in row['facts'] if fact['galleryUse'] == 'seller-software']
                self.assertEqual([(fact['scope'], fact['text']) for fact in software_facts],
                                 [('sold', 'Windows 11 Pro'), ('sold', 'Microsoft Office')])
                self.assertEqual(row['onImageText'].count('Windows 11 Pro'), 1)
                self.assertEqual(row['onImageText'].count('Microsoft Office'), 1)
        self.assertEqual(product['slots'][front]['onImageText'], ['Backlit Keyboard', 'Windows 11 Pro'])
        self.assertEqual(slots[front]['status'], 'PLANNED')
        self.assertEqual(plan['deliveryFolder'], '02_IMAGES/brand')
        self.assertEqual(slots[front]['deliveryFolder'], '02_IMAGES/brand/with office')
        self.assertNotIn('deliveryFolder', slots[angle])
        front_points = slots[front]['graphicsPlan']['sellingPoints']
        self.assertEqual([point['id'] for point in front_points],
                         ['backlit', 'front-cpu-badge', 'front-gpu-badge',
                          'seller-windows-11-pro', 'seller-microsoft-office'])
        self.assertEqual([point['graphic']['id'] for point in front_points[1:3]],
                         ['intel-core-ultra-7', 'intel-arc-graphics'])
        self.assertEqual([point['shortText'] for point in front_points[1:3]], [None, None])
        self.assertEqual(front_points[-1]['renderTreatment'], {'background': 'transparent', 'frame': False})
        angle_points = slots[angle]['graphicsPlan']['sellingPoints']
        self.assertEqual([point['id'] for point in angle_points],
                         ['backlit', 'seller-windows-11-pro', 'seller-microsoft-office'])
        self.assertNotIn('renderTreatment', angle_points[-1])

        for slot in ENHANCED_SLOTS:
            original = product['slots'][slot]
            for design in (None, {}, dict(CENTERED_LOGO, role=' '), dict(INLINE_LOGO, composition='  '),
                           dict(CENTERED_LOGO, composition='LCD')):
                with self.subTest(slot=slot, design=design):
                    invalid = dict(original)
                    del invalid['oemLogoDesign']
                    if design is not None:
                        invalid['oemLogoDesign'] = design
                    variant = dict(product, slots={**product['slots'], slot: invalid})
                    rows = build_plan({'entries': []}, variant, rules, registry)['slots']
                    self.assertEqual([r['slot'] for r in rows if r['status'] == 'REVIEW_REQUIRED'], [slot])

        for computer in ('classic-laptop', 'all-in-one-desktop', 'tower-desktop', 'mini'):
            with self.subTest(computer=computer):
                variant = {**product, 'computerType': computer}
                del variant['oemLogo']
                if computer in ('tower-desktop', 'mini'):
                    variant['slots'] = {key: dict(value) for key, value in product['slots'].items()}
                    for slot in ENHANCED_SLOTS:
                        del variant['slots'][slot]['oemLogoDesign']
                rows = build_plan({'entries': []}, variant, rules, registry)['slots']
                for row in rows:
                    if row['slot'] == strict or computer in ('tower-desktop', 'mini'):
                        self.assertNotIn('oemLogo', row)
                        self.assertEqual(row['status'], 'PLANNED')
                    else:
                        self.assertEqual(row['oemLogo']['placement'], 'LCD')
                        self.assertEqual(row['status'], 'REVIEW_REQUIRED')
                        self.assertTrue(row['blockers'])

        product['slots'][angle]['oemLogoPlacement'] = 'SAFE_AREA'
        outside = build_plan({'entries': []}, product, rules, registry)['slots']
        self.assertEqual([row['slot'] for row in outside if row['status'] == 'REVIEW_REQUIRED'], [angle])

        # A stale brief or a registry lacking the actual family cannot approve the front.
        product['selectedSlots'] = [front]
        product['slots'] = {front: product['slots'][front]}
        del product['enhancedSellingPoints']
        family_only = [asset for asset in registry['assets'] if asset['id'] != 'intel-arc-graphics']
        gpu_master = next(asset for asset in registry['assets'] if asset['id'] == 'intel-arc-graphics')
        exact_model = {**gpu_master, 'id': 'arc-140v-model',
                       'match': {**gpu_master['match'], 'gpuModel': '140V'}}
        pending = build_plan({'entries': []}, product, rules,
                             {'assets': [*family_only, exact_model]})['slots'][0]
        self.assertEqual(pending['status'], 'REVIEW_REQUIRED')
        self.assertTrue(any('GPU' in reason for reason in pending['blockers']))
        gpu_point = next(p for p in pending['graphicsPlan']['sellingPoints'] if p['id'] == 'front-gpu-badge')
        self.assertIsNone(gpu_point['graphic'])
        self.assertIsNone(gpu_point['shortText'])

        product['slots'][front]['factIds'].remove('factory-cpu')
        pending = build_plan({'entries': []}, product, rules, registry)['slots'][0]
        self.assertEqual(pending['status'], 'REVIEW_REQUIRED')
        self.assertTrue(any('CPU' in reason for reason in pending['blockers']))

    def _gift_inputs(self, stylus=False):
        root = Path(__file__).resolve().parents[2]
        rules = json.loads((root / 'assets/listing-gallery-policy.json').read_text(encoding='utf-8'))
        registry_path = root / 'assets/branding/library/asset-registry.json'
        registry = json.loads(registry_path.read_text(encoding='utf-8'))
        front = ENHANCED_SLOTS[0]
        product = brief('factory', front, role='enhanced-front', graphicLayout='inside the display',
                        onImageText=[], productSourceIds=['front-photo'], oemLogoDesign=CENTERED_LOGO.copy())
        product['oemLogo'] = self._logo_asset()
        product['variationScope'] = {'description': 'Same chassis', 'evidence': 'OEM photos',
                                     'status': 'verified'}
        product['productSources']['front-photo'] = {
            'description': 'Exact front view', 'locator': 'front.png', 'status': 'usable',
        }
        product['facts']['sku'].update(galleryUse='product-evidence', graphicContext={
            'cpuBrand': 'Intel', 'cpuFamily': 'Core Ultra', 'cpuTier': '7',
            'gpuBrand': 'Intel', 'gpuFamily': 'Arc',
        })
        product['giftSet'] = {'id': 'five-piece-accessory-set', 'status': 'verified',
                              'source': 'Seller confirmed the set for this Virtual ID'}
        if stylus:
            product['giftSet'].update(variant='jtd-stylus', source='Seller confirmed the Stylus Pen set')
            product['facts']['display'] = {
                'text': 'Touchscreen', 'source': 'OEM panel specification', 'status': 'verified',
                'scope': 'shared', 'galleryUse': 'shared-feature',
                'graphicContext': {'verifiedFeatures': ['touchscreen']},
            }
            product['slots'][front]['factIds'].append('display')
        return product, rules, registry

    def test_front_logo_design_allows_different_visual_roles_on_the_same_model(self):
        product, rules, registry = self._gift_inputs()
        product['computerType'] = 'all-in-one-desktop'
        for design in (CENTERED_LOGO, INLINE_LOGO):
            with self.subTest(design=design):
                product['slots'][ENHANCED_SLOTS[0]]['oemLogoDesign'] = design.copy()
                result = build_plan({'entries': []}, product, rules, registry)
                front = result['slots'][0]
                self.assertEqual(front['status'], 'PLANNED')
                self.assertEqual(front['graphicsPlan']['oemLogo']['design'], design)
                self.assertEqual(result['giftSetFront']['oemLogo']['design'], design)

    def test_invalid_oem_artwork_blocks_only_logo_versions_of_the_front_and_gift(self):
        product, rules, registry = self._gift_inputs()
        product['giftSet']['variant'] = 'jtd'
        for change in ({'brand': 'JTD'}, {'brand': 'Intel'}, {'status': 'pending'},
                       {'sha256': '0' * 64}, {'path': 'missing.png'}):
            with self.subTest(change=change):
                variant = {**product, 'oemLogo': {**product['oemLogo'], **change}}
                plan = build_plan({'entries': []}, variant, rules, registry)
                for row in (plan['slots'][0], plan['giftSetFront']):
                    self.assertEqual(row['status'], 'REVIEW_REQUIRED')
                    self.assertTrue(row['blockers'])
                self.assertEqual(plan['giftSetInfo']['status'], 'PLANNED')
                self.assertEqual(plan['giftSetInfo']['blockers'], [])
                self.assertEqual(len(plan['baseGallery']['items']), 3)
                for row in plan['baseGallery']['items']:
                    self.assertEqual(row['status'], 'PLANNED')
                    self.assertEqual(row['blockers'], [])
                self.assertEqual([item['reviewStatus'] for item in plan['withLogo']['items']],
                                 ['REVIEW_REQUIRED', 'REVIEW_REQUIRED'])

    def test_logo_copies_use_base_folders_and_exclude_the_gift_introduction(self):
        front = ENHANCED_SLOTS[0]
        office, gifts = '02_IMAGES/brand/with office', '02_IMAGES/brand/with gift set'
        for variant in (None, 'jtd', 'jtd-stylus'):
            with self.subTest(variant=variant):
                product, rules, registry = self._gift_inputs(stylus=variant == 'jtd-stylus')
                if variant:
                    product['giftSet']['variant'] = variant
                plan = build_plan({'entries': []}, product, rules, registry)
                gift, info = (plan[name]['outputFileName'] for name in ('giftSetFront', 'giftSetInfo'))
                base = plan['baseGallery']['items']
                self.assertCountEqual([item['key'] for item in base], [front, gift, info])
                self.assertEqual({item['key']: item['deliveryFolder'] for item in base},
                                 {front: office, gift: gifts, info: gifts})
                for item in base:
                    self.assertEqual(item['status'], 'PLANNED')
                    self.assertEqual(item['blockers'], [])
                    self.assertTrue(item['checks'])
                self._assert_logo_sources(plan, {front: office, gift: gifts})
                outputs = {item['reviewKey']: item for item in plan['withLogo']['items']}
                self.assertEqual(outputs[front]['outputFileName'],
                                 'VL-TEST_BRAND_MAIN-ENHANCED-FRONT_WITH-OFFICE_WITH-LOGO.png')
                self.assertEqual(outputs[gift]['outputFileName'], Path(gift).stem + '_WITH-LOGO.png')
                self.assertEqual(outputs[gift]['reviewStatus'], 'PENDING')
                self.assertEqual(outputs[front]['reviewStatus'], 'PENDING')
                self.assertIn('黑印', outputs[gift]['backgroundRule'])
                self.assertIn('黑印', plan['giftSetFront']['oemLogo']['backgroundRule'])
                self.assertNotIn('noDarkBacking', plan['giftSetFront']['oemLogo'])
                self.assertNotIn('backgroundRule', plan['giftSetInfo'])
                self.assertTrue(all('backgroundRule' not in item for item in base))
                self.assertNotIn('framing', outputs[front])
                self.assertNotIn('framing', plan['giftSetInfo'])
                self.assertTrue(all('framing' not in item for item in base))
                if variant == 'jtd-stylus':
                    self.assertNotIn('framing', outputs[gift])
                else:
                    framing = outputs[gift]['framing']
                    self.assertEqual(framing['targetFillPercent'], [92, 94])
                    self.assertEqual(framing['minMarginPercent'], 2.5)
                    self.assertEqual(framing['maxCenterOffsetPercent'], 1)
                    self.assertNotIn('measured', framing)
                base_checks = {item['key']: item['checks'] for item in base}
                for key, row in ((front, plan['slots'][0]), (gift, plan['giftSetFront'])):
                    self.assertTrue(set(base_checks[key]) < set(row['checks']))
                self.assertEqual(base_checks[info], plan['giftSetInfo']['checks'])

    def _gift_delivery(self, variant):
        product, rules, registry = self._gift_inputs(stylus=variant == 'jtd-stylus')
        product['giftSet']['variant'] = variant
        root = Path(__file__).resolve().parents[2] / 'assets/branding'
        master = product['oemLogo']
        folder = Path(master['path']).parent
        plan = build_plan({'entries': []}, product, rules, registry)
        front = ENHANCED_SLOTS[0]
        gift = plan['giftSetFront']['outputFileName']
        info = plan['giftSetInfo']['outputFileName']

        def image(name, source):
            path = folder / name
            data = (root / source).read_bytes()
            path.write_bytes(data)
            return dict(path=str(path), sha256=hashlib.sha256(data).hexdigest())

        originals = {key: dict(image(key, 'windows-11-pro-lockup.png'), approved=True)
                     for key in (front, gift, info)}
        copies = {}
        for item, asset in zip(plan['withLogo']['items'],
                               ['windows-11-pro-lockup.png', 'library/microsoft-office-suite-logo.png']):
            copies[item['reviewKey']] = dict(
                image(item['outputFileName'], asset), brand='HP', placement='LCD', visible=True, addedCount=1,
                logoSha256=master['sha256'], designIntegrated=True, noDarkBacking=True,
                integrationEvidence='The original gradient runs through the wordmark above the badges.')
        review = dict(virtualId=product['virtualId'], baseGallery=originals, slots=copies)

        def reviewed_plan():
            return build_plan({'entries': []}, product, rules, registry, logo_review=review)

        return reviewed_plan, review, gift, info

    def test_front_and_gift_require_separate_background_reviews_before_upload(self):
        reviewed_plan, review, gift, _ = self._gift_delivery('jtd-stylus')
        self.assertEqual(reviewed_plan()['withLogo']['status'], 'READY_FOR_UPLOAD')
        for key in (ENHANCED_SLOTS[0], gift):
            with self.subTest(key=key):
                record = review['slots'][key]
                del record['noDarkBacking']
                plan = reviewed_plan()
                self.assertEqual(plan['withLogo']['status'], 'REVIEW_REQUIRED')
                row = plan['giftSetFront'] if key == gift else plan['slots'][0]
                self.assertEqual(row['oemLogo']['reviewStatus'], 'REVIEW_REQUIRED')
                self.assertNotIn('noDarkBacking', row['oemLogo'])
                record['noDarkBacking'] = True

    def test_logo_delivery_waits_for_the_gift_card_but_never_brands_it(self):
        reviewed_plan, review, _, info = self._gift_delivery('jtd-stylus')
        self.assertEqual(reviewed_plan()['withLogo']['status'], 'READY_FOR_UPLOAD')
        self.assertNotIn(info, review['slots'])
        del review['baseGallery'][info]
        blocked = reviewed_plan()['withLogo']
        self.assertEqual(blocked['status'], 'REVIEW_REQUIRED')
        self.assertIn(info, blocked['blockers'][0])

    def test_gift_logo_framing_checks_actual_combined_bounds_before_delivery(self):
        reviewed_plan, review, gift, _ = self._gift_delivery('jtd')
        copy = review['slots'][gift]
        for case, bounds, valid in [
            ('wide tent', (30, 155, 970, 845), True),
            ('tall laptop', (50, 40, 950, 960), True),
            ('excess whitespace', (100, 120, 900, 880), False),
            ('too large', (25, 150, 975, 850), False),
            ('off center', (35, 120, 965, 830), False),
            ('left margin under 2.5%', (22, 155, 962, 845), False),
        ]:
            with self.subTest(case=case):
                data = gift_png(*bounds)
                Path(copy['path']).write_bytes(data)
                copy['sha256'] = hashlib.sha256(data).hexdigest()
                plan = reviewed_plan()
                delivery = plan['withLogo']
                item = next(row for row in delivery['items'] if row['reviewKey'] == gift)
                expected = 'PASSED' if valid else 'REVIEW_REQUIRED'
                self.assertEqual(plan['giftSetFront']['oemLogo']['reviewStatus'], expected)
                self.assertEqual(item['reviewStatus'], expected)
                self.assertEqual(delivery['status'], 'READY_FOR_UPLOAD' if valid else 'REVIEW_REQUIRED')
                self.assertEqual(plan['slots'][0]['oemLogo']['reviewStatus'], 'PASSED')
                left, top, right, bottom = bounds
                self.assertEqual(item['framing']['measured']['fillPercent'], max(right - left, bottom - top) / 10)

    def test_gift_front_requires_its_own_lcd_logo_review_for_each_variant(self):
        # Use different sample PNG bytes to distinguish the standard and gift outputs.
        def record(master, name, data):
            path = Path(master['path']).with_name(name)
            path.write_bytes(data)
            evidence = ('The petals frame the logo without touching the badge row.' if name == ENHANCED_SLOTS[0]
                        else 'The gift box leaves the logo framed by the petals and the badge row clear.')
            return dict(brand='HP', placement='LCD', visible=True, addedCount=1, logoSha256=master['sha256'],
                        designIntegrated=True, noDarkBacking=True, integrationEvidence=evidence,
                        path=str(path), sha256=hashlib.sha256(data).hexdigest())

        standard_png = (Path(__file__).resolve().parents[2] / 'assets/branding/windows-11-pro-lockup.png').read_bytes()
        sample = gift_png(35, 55, 965, 945)
        for variant in (None, 'jtd', 'jtd-stylus'):
            with self.subTest(variant=variant):
                product, rules, registry = self._gift_inputs(stylus=variant == 'jtd-stylus')
                if variant:
                    product['giftSet']['variant'] = variant
                plan = build_plan({'entries': []}, product, rules, registry)
                gift = plan['giftSetFront']
                logo = gift['oemLogo']
                self.assertIs(logo['required'], True)
                self.assertEqual(logo['reviewStatus'], 'PENDING')
                self.assertEqual(logo['placement'], 'LCD')
                for key in ('brand', 'placement', 'sha256', 'design'):
                    self.assertEqual(logo[key], plan['slots'][0]['oemLogo'][key])
                self.assertNotIn('oemLogo', plan['giftSetInfo'])

                name = gift['outputFileName']
                front = record(product['oemLogo'], ENHANCED_SLOTS[0], standard_png)
                final = record(product['oemLogo'], name, sample)
                intro = record(product['oemLogo'], plan['giftSetInfo']['outputFileName'], sample)
                revision = record(product['oemLogo'], name.replace('.png', '_v2.png'), sample)
                copied = record(product['oemLogo'], name.replace('.png', '_v3.png'), standard_png)
                unconfirmed = {k: v for k, v in final.items() if k != 'designIntegrated'}
                unchecked = {k: v for k, v in final.items() if k != 'noDarkBacking'}
                undocumented = {k: v for k, v in final.items() if k != 'integrationEvidence'}
                for candidate in (None, front, intro, copied, dict(final, brand='JTD'), dict(final, visible=False),
                                  dict(final, addedCount=2), dict(final, placement='SAFE_AREA'),
                                  unconfirmed, undocumented, dict(final, designIntegrated=False),
                                  unchecked, dict(final, noDarkBacking=False), dict(final, noDarkBacking='true'),
                                  dict(final, noDarkBacking=1),
                                  dict(final, designIntegrated='true'), dict(final, integrationEvidence='已融合'),
                                  dict(final, integrationEvidence='  '), dict(final, integrationEvidence=True),
                                  dict(final, path='missing.png'), final, revision):
                    with self.subTest(candidate=candidate):
                        review = {'virtualId': product['virtualId'], 'slots': {ENHANCED_SLOTS[0]: front}}
                        if candidate is not None:
                            review['slots'][name] = candidate
                        result = build_plan({'entries': []}, product, rules, registry, logo_review=review)
                        standard = result['slots'][0]['oemLogo']
                        self.assertEqual(standard['reviewStatus'], 'PASSED')
                        self.assertIs(standard['noDarkBacking'], True)
                        self.assertEqual(standard['integrationEvidence'], front['integrationEvidence'])
                        self.assertEqual(result['slots'][0]['status'], 'PLANNED')
                        valid = candidate is final or candidate is revision
                        expected = 'PASSED' if valid else 'REVIEW_REQUIRED'
                        reviewed = result['giftSetFront']['oemLogo']
                        self.assertEqual(reviewed['reviewStatus'], expected)
                        if valid:
                            self.assertIs(reviewed['noDarkBacking'], True)
                            self.assertEqual(reviewed['integrationEvidence'], candidate['integrationEvidence'])
                        else:
                            self.assertNotIn('noDarkBacking', reviewed)
                            self.assertNotIn('integrationEvidence', reviewed)
                        status = 'PLANNED' if valid else 'REVIEW_REQUIRED'
                        self.assertEqual(result['giftSetFront']['status'], status)
                        self.assertEqual(result['giftSetInfo']['status'], 'PLANNED')
                        self.assertEqual(result['baseGallery']['items'], plan['baseGallery']['items'])
                        copies = {item['reviewKey']: item['reviewStatus'] for item in result['withLogo']['items']}
                        self.assertEqual(copies, {ENHANCED_SLOTS[0]: 'PASSED', name: expected})

    def test_screenless_gift_front_has_no_new_logo_requirement(self):
        product, rules, registry = self._gift_inputs()
        del product['oemLogo']
        del product['slots'][ENHANCED_SLOTS[0]]['oemLogoDesign']
        for computer in ('tower-desktop', 'mini'):
            product['computerType'] = computer
            result = build_plan({'entries': []}, product, rules, registry,
                                logo_review={'virtualId': product['virtualId'], 'slots': {}})
            self._assert_logo_sources(result, {})
            self.assertEqual(len(result['baseGallery']['items']), 3)
            for key in ('giftSetFront', 'giftSetInfo'):
                self.assertNotIn('oemLogo', result[key])
                self.assertEqual(result[key]['status'], 'PLANNED')

    def test_verified_gift_set_plans_front_then_introduction(self):
        product, rules, registry = self._gift_inputs()
        front = ENHANCED_SLOTS[0]
        plan = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual([slot['slot'] for slot in plan['slots']], [front])
        self.assertEqual(plan['slots'][0]['deliveryFolder'], '02_IMAGES/brand/with office')
        self.assertEqual(plan['slots'][0]['status'], 'PLANNED')
        gift = plan['giftSetFront']
        self.assertEqual(gift['sourceSlot'], front)
        self.assertEqual(gift['sourceDeliveryFolder'], '02_IMAGES/brand/with office')
        self.assertTrue(gift['requiresApprovedSource'])
        self.assertEqual(gift['deliveryFolder'], '02_IMAGES/brand/with gift set')
        self.assertEqual(gift['outputFileName'], 'VL-TEST_BRAND_MAIN-ENHANCED-FRONT_WITH-GIFT-SET.png')
        self.assertEqual(gift['writeMode'], 'create-only')
        self.assertTrue(gift['preserveCanvasAndProduct'])
        self.assertEqual(gift['addedText'], [])
        self.assertEqual(gift['accessories'], ['Mouse', 'Mouse Pad', '7-in-1 USB-C Hub',
                                               'Multi-Charging Cable', 'USB-C Cable'])
        self.assertEqual(gift['assetLocator'], 'deliverable/gift set/Gift Set Sticker.png')
        self.assertEqual(gift['status'], 'PLANNED')

        info = plan['giftSetInfo']
        self.assertEqual(info['dependsOn'], 'giftSetFront')
        self.assertTrue(info['requiresApprovedGiftSetFront'])
        self.assertEqual(info['deliveryFolder'], gift['deliveryFolder'])
        self.assertEqual(info['writeMode'], 'create-only')
        self.assertEqual(info['outputFileName'], 'VL-TEST_BRAND_GIFT-SET.png')
        self.assertNotEqual(info['outputFileName'], gift['outputFileName'])
        self.assertEqual(info['assetLocator'], 'deliverable/gift set/Gift Set.png')
        self.assertFalse(info['backgroundPaletteOnly'])
        self.assertNotIn('copy', info['preserve'])
        self.assertEqual(set(info['preserve']), {'amounts', 'priceReferences', 'logos', 'icons',
                                                 'accessories', 'layout', 'modelPalette'})
        self.assertEqual(info['status'], 'PLANNED')

        product['giftSet']['variant'] = 'jtd'
        jtd = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual(jtd['slots'], plan['slots'])
        jtd_front = jtd['giftSetFront']
        self.assertEqual(jtd_front['offer']['variant'], 'jtd')
        self.assertEqual(jtd_front['assetLocator'], 'deliverable/gift set/Gift Set Box JTD.png')
        self.assertFalse(jtd_front['preserveCanvasAndProduct'])
        self.assertIn('完整露出键盘和触控板', jtd_front['placement'])
        jtd_info = jtd['giftSetInfo']
        self.assertEqual(jtd_info['assetLocator'], 'deliverable/gift set/Gift Set JTD.png')
        self.assertEqual(jtd_info['preserve'], info['preserve'])
        self.assertTrue(any('JTD 标志和黑色锁边' in check for check in jtd_info['checks']))
        self.assertFalse(jtd_info['backgroundPaletteOnly'])

        product['giftSet']['variant'] = 'unrecognized'
        with self.assertRaisesRegex(ValueError, 'giftSet.variant is unsupported'):
            build_plan({'entries': []}, product, rules, registry)
        del product['giftSet']['variant']

        product['giftSet']['infoAssetLocator'] = 'approved/Gift Details.png'
        custom = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual(custom['giftSetInfo']['assetLocator'], 'approved/Gift Details.png')
        self.assertEqual(custom['giftSetFront']['assetLocator'], gift['assetLocator'])

        product['giftSet']['infoAssetLocator'] = ''
        missing_info = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual(missing_info['giftSetFront']['status'], 'PLANNED')
        self.assertEqual(missing_info['giftSetInfo']['status'], 'REVIEW_REQUIRED')
        del product['giftSet']['infoAssetLocator']

        product['giftSet']['status'] = 'pending'
        pending = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual(pending['slots'][0]['status'], 'PLANNED')
        self.assertEqual(pending['giftSetFront']['status'], 'REVIEW_REQUIRED')
        self.assertTrue(pending['giftSetFront']['blockers'])
        self.assertEqual(pending['giftSetInfo']['status'], 'REVIEW_REQUIRED')
        self.assertTrue(pending['giftSetInfo']['blockers'])

        product['giftSet']['status'] = 'verified'
        product['giftSet']['assetLocator'] = 'approved/set.png'
        product['productSources']['front-photo']['status'] = 'missing'
        pending = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual(pending['slots'][0]['status'], 'REVIEW_REQUIRED')
        self.assertEqual(pending['giftSetFront']['status'], 'REVIEW_REQUIRED')
        self.assertEqual(pending['giftSetFront']['assetLocator'], 'approved/set.png')
        self.assertEqual(pending['giftSetInfo']['status'], 'REVIEW_REQUIRED')
        for item in pending['baseGallery']['items']:
            self.assertEqual(item['status'], 'REVIEW_REQUIRED')
            self.assertTrue(item['blockers'])

    def test_jtd_info_uses_approved_copy_in_prompt_and_review_for_both_sets(self):
        approved = [
            'Included with This Laptop', 'Included Software', 'Windows 11 Pro',
            'Standalone retail price', '$199.99', 'Microsoft 365', 'Office Home 2024 retail reference',
            '$179.99', 'JTD 5-Piece Accessory Bundle', '$129 Value',
            'All software and accessories shown are included with your purchase.',
        ]
        for variant in ('jtd', 'jtd-stylus'):
            with self.subTest(variant=variant):
                product, rules, registry = self._gift_inputs(stylus=variant == 'jtd-stylus')
                product['giftSet']['variant'] = variant
                plan = build_plan({'entries': []}, product, rules, registry)
                info = plan['giftSetInfo']
                self.assertEqual(info['onImageText'], approved)
                self.assertEqual(plan['giftSetFront']['addedText'], [])
                self.assertNotIn('generationPrompt', plan['giftSetFront'])
                self.assertEqual(plan['slots'][0]['onImageText'], ['Windows 11 Pro', 'Microsoft Office'])
                for content in (info['generationPrompt'], '\n'.join(info['checks'])):
                    for phrase in [*approved, *info['accessories'], info['styleReference'],
                                   '仅作价格参考', '软件图标', 'JTD 标志和黑色锁边', 'Multi Charging Cable',
                                   '上三下二', '保留句号']:
                        self.assertIn(phrase, content)
                    self.assertIn('不得残留', content)
                    self.assertIn('Lifetime Office 365', content)
                    self.assertNotIn('只换背景', content)
                    self.assertNotIn('保留原文案', content)

    def test_gift_info_uses_form_factor_and_reads_copy_from_policy(self):
        product, rules, registry = self._gift_inputs()
        product['giftSet']['variant'] = 'jtd'
        copy = rules['giftSetFront']['infoCard']['copy']
        copy['footer'] = 'Updated approved footer.'
        copy['jtd']['accessoryValue'] = 'Updated approved value'
        for computer in ('classic-laptop', 'all-in-one-desktop', 'tower-desktop', 'mini'):
            with self.subTest(computer=computer):
                product['computerType'] = computer
                info = build_plan({'entries': []}, product, rules, registry)['giftSetInfo']
                expected = 'Included with This Laptop' if computer == 'classic-laptop' else 'Included with This Computer'
                for content in (info['onImageText'], info['generationPrompt'], '\n'.join(info['checks'])):
                    self.assertIn(expected, content)
                    self.assertIn(copy['footer'], content)
                    self.assertIn(copy['jtd']['accessoryValue'], content)

    def test_legacy_gift_info_respects_verified_accessory_brand(self):
        product, rules, registry = self._gift_inputs()
        base_front = build_plan({'entries': []}, product, rules, registry)['giftSetFront']
        product['giftSet']['brand'] = ' JTD '
        plan = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual(plan['giftSetFront'], base_front)
        self.assertTrue(plan['giftSetInfo']['assetLocator'].endswith('Gift Set JTD.png'))
        self.assertIn('JTD 5-Piece Accessory Bundle', plan['giftSetInfo']['onImageText'])

        product['giftSet']['infoAssetLocator'] = 'approved/other.png'
        for brand in ('', 'Another Brand'):
            with self.subTest(brand=brand):
                product['giftSet']['brand'] = brand
                info = build_plan({'entries': []}, product, rules, registry)['giftSetInfo']
                self.assertEqual(info['assetLocator'], 'approved/other.png')
                self.assertIn('5-Piece Accessory Bundle', info['onImageText'])
                for phrase in ('JTD', '$129', '$179.99', '$199.99'):
                    self.assertNotIn(phrase, json.dumps(info))
        product['giftSet']['variant'] = 'jtd'
        with self.assertRaisesRegex(ValueError, 'giftSet.brand conflicts'):
            build_plan({'entries': []}, product, rules, registry)

    def test_stylus_front_separates_pen_and_info_shows_all_five(self):
        product, rules, registry = self._gift_inputs(stylus=True)
        plan = build_plan({'entries': []}, product, rules, registry)
        front, info = plan['giftSetFront'], plan['giftSetInfo']
        boxed = ['Mouse', 'Mouse Pad', '7-in-1 USB-C Hub', 'Multi-Charging Cable']
        self.assertEqual(front['boxedItems'], boxed)
        self.assertTrue(front['assetLocator'].endswith('Gift Set Box JTD - 4 Piece.png'))
        self.assertTrue(front['stylus']['assetLocator'].endswith('Stylus Pen - White.png'))
        self.assertIn('笔尖', front['stylus']['placement'])
        self.assertTrue(info['assetLocator'].endswith('Gift Set JTD - Stylus Pen.png'))
        self.assertEqual(front['outputFileName'], 'VL-TEST_BRAND_MAIN-ENHANCED-FRONT_WITH-GIFT-SET_STYLUS-PEN.png')
        self.assertEqual(info['outputFileName'], 'VL-TEST_BRAND_GIFT-SET_STYLUS-PEN.png')
        for image in (front, info):
            self.assertEqual(image['accessories'], boxed + ['Stylus Pen'])
            self.assertEqual(image['status'], 'PLANNED')
            self.assertEqual(image['writeMode'], 'create-only')
            self.assertEqual(image['deliveryFolder'], '02_IMAGES/brand/with gift set')

        product['giftSet']['variant'] = 'jtd'
        regular = build_plan({'entries': []}, product, rules, registry)
        self.assertEqual(regular['slots'], plan['slots'])
        self.assertNotIn('stylus', regular['giftSetFront'])
        self.assertEqual(regular['giftSetFront']['accessories'], boxed + ['USB-C Cable'])
        self.assertTrue(regular['giftSetInfo']['assetLocator'].endswith('Gift Set JTD.png'))

    def test_stylus_requires_verified_offer_and_shared_touchscreen(self):
        for case in ('no-touch', 'pending-touch', 'unshared-touch', 'unused-touch', 'pending-offer',
                     'pending-scope', 'screenless'):
            with self.subTest(case=case):
                product, rules, registry = self._gift_inputs(stylus=True)
                if case == 'no-touch':
                    product['facts']['display']['graphicContext']['verifiedFeatures'] = []
                elif case == 'pending-touch':
                    product['facts']['display']['status'] = 'pending'
                elif case == 'unshared-touch':
                    product['facts']['display']['scope'] = 'factory'
                elif case == 'unused-touch':
                    product['slots'][ENHANCED_SLOTS[0]]['factIds'].remove('display')
                elif case == 'pending-offer':
                    product['giftSet']['status'] = 'pending'
                elif case == 'pending-scope':
                    product['variationScope']['status'] = 'pending'
                else:
                    product['computerType'] = 'mini'
                    del product['slots'][ENHANCED_SLOTS[0]]['oemLogoDesign']
                plan = build_plan({'entries': []}, product, rules, registry)
                for key in ('giftSetFront', 'giftSetInfo'):
                    self.assertEqual(plan[key]['status'], 'REVIEW_REQUIRED')
                    self.assertTrue(plan[key]['blockers'])

    def test_stylus_rejects_cable_set_artwork(self):
        for key, name in [('assetLocator', 'Gift Set Box JTD.png'), ('infoAssetLocator', 'Gift Set JTD.png')]:
            with self.subTest(key=key):
                product, rules, registry = self._gift_inputs(stylus=True)
                product['giftSet'][key] = 'deliverable/gift set/' + name
                with self.assertRaises(ValueError):
                    build_plan({'entries': []}, product, rules, registry)

    def test_brand_ports_image_keeps_configuration_copy_out_of_the_port_map(self):
        slot = 'PT08.png'
        product = brief('factory', slot, role='ports', onImageText=['USB-C Charging', 'HDMI'])
        product['variationScope'] = {'description': 'Same chassis', 'evidence': 'Verified port map', 'status': 'pending'}
        product['facts']['sku']['galleryUse'] = 'shared-feature'
        rules = {**policy('factory', ['shared']), 'galleryContent': 'shared-features',
                 'soldOperatingSystem': 'Windows 11 Pro'}
        result = build_plan({'entries': []}, product, rules)
        self.assertEqual(result['listingOperatingSystem'], 'Windows 11 Pro')
        self.assertNotIn('configuration', result)
        self.assertNotIn('giftSetFront', result)
        self.assertEqual(result['slots'][0]['onImageText'], ['USB-C Charging', 'HDMI'])
        for label in ('Windows 11 Pro', '512 GB', '1920 × 1200', 'Radeon 880M'):
            with self.subTest(label=label):
                product['slots'][slot]['onImageText'] = [label]
                with self.assertRaisesRegex(ValueError, 'configuration copy'):
                    build_plan({'entries': []}, product, rules)

    def test_brand_variation_gallery_rejects_configuration_assets_and_unclassified_claims(self):
        slot = ENHANCED_SLOTS[0]
        product = brief('factory', slot, role='enhanced-front', graphicLayout='within LCD', onImageText=[])
        product['variationScope'] = {'description': 'Example gallery', 'evidence': 'Shared features', 'status': 'verified'}
        rules = {**policy('factory', ['shared']), 'galleryContent': 'shared-features',
                 'soldOperatingSystem': 'Windows 11 Pro'}
        registry = {'assets': []}
        product['enhancedSellingPoints'] = [
            {'id': 'os', 'factIds': ['sku'], 'assetKinds': ['OS_IDENTITY'], 'shortText': 'Windows 11 Pro'}
        ]
        with self.assertRaisesRegex(ValueError, 'shared features or internal exact-model evidence'):
            build_plan({'entries': []}, product, rules, registry)
        product['facts']['sku']['galleryUse'] = 'shared-feature'
        with self.assertRaisesRegex(ValueError, 'common Brand function'):
            build_plan({'entries': []}, product, rules, registry)


if __name__ == '__main__':
    unittest.main()
