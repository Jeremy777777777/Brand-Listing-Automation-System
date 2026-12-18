"""Validate buyer-facing Brand gallery content for reuse across configurations."""

import re

from brand_assets import eligible
from enhanced_main_graphics import ENHANCED_SLOTS, graphic_context, select_graphic


CONFIGURATION_COPY = re.compile(
    r'\b(?:Windows|Ryzen|Radeon|GeForce|NVIDIA|Xeon|Core\s+(?:i[3579]|Ultra)|'
    r'CPU|GPU|NPU|RAM|(?:LP)?DDR\d\w*|SSD|HDD|NVMe|FHD|WUXGA|QHD|UHD|[2458]K)\b|'
    r'\bi[3579]-?\d{3,5}\w*\b|\b(?:USB(?:-C)?|HDMI|DisplayPort|Wi-Fi|Bluetooth)\s+\d(?:\.\d+)?\b|'
    r'\d[\d.,]*\s*(?:GB|TB|Hz|GHz|Wh|W|lb|kg|MP|Gbps|inches?)\b|'
    r'\d{3,4}\s*[×x]\s*\d{3,4}|处理器|显卡|内存|硬盘|系统版本',
    re.IGNORECASE,
)
CONFIGURATION_ICONS = {'processor', 'graphics', 'npu', 'memory', 'fixed-memory',
                       'ssd', 'storage-options', 'high-resolution-display', 'high-refresh-display'}


def validate_variation_scope(product):
    scope = product.get('variationScope')
    if not isinstance(scope, dict) or any(not scope.get(key, '').strip() for key in ('description', 'evidence')):
        raise ValueError('Brand galleries require a variation scope and the evidence for sharing it')
    if scope.get('status') not in ('verified', 'pending'):
        raise ValueError('Variation scope status must be verified or pending')
    return scope


def check_gallery_copy(text, slot):
    match = CONFIGURATION_COPY.search(text)
    if match:
        raise ValueError(f'{slot}: configuration copy is outside the shared Brand gallery: {match.group()}')


def plan_seller_software(registry, offer):
    assets = {asset['id']: asset for asset in registry['assets']}
    facts, points = [], []
    for badge in offer['badges']:
        asset = assets.get(badge['assetId'])
        if (not asset or asset['kind'] not in ('OS_IDENTITY', 'SOFTWARE_IDENTITY')
                or not eligible(asset, badge['graphicContext'])):
            raise ValueError(f'{badge["label"]}: seller software requires the registered badge {badge["assetId"]}')
        fact_id = badge['id']
        label = badge['label']
        facts.append({'id': fact_id, 'text': label, 'source': offer['source'],
                      'status': 'verified', 'scope': 'sold', 'galleryUse': 'seller-software'})
        graphic = {key: asset[key] for key in ('id', 'identity', 'kind', 'path', 'sha256')}
        points.append({'id': fact_id, 'label': label, 'factIds': [fact_id],
                       'graphic': graphic, 'shortText': None, 'reason': None})
    return facts, points


def plan_front_component_badges(registry, facts, slot):
    points = []
    for component in ('cpu', 'gpu'):
        keys = {f'{component}{field}' for field in ('Brand', 'Family', 'Tier', 'Series')}
        evidence = []
        for fact in facts:
            if fact['status'] != 'verified' or fact.get('galleryUse') != 'product-evidence':
                continue
            identity = {key: value for key, value in fact.get('graphicContext', {}).items() if key in keys}
            if identity:
                evidence.append({'id': fact['id'], 'graphicContext': identity})

        label = component.upper()
        context = graphic_context(evidence)
        asset = select_graphic(registry, {'assetKinds': [f'{label}_FAMILY_BADGE']}, context, slot)
        reason = None
        if not asset:
            reason = (f'{label}：缺少匹配的系列徽标，需补充可核实的原版素材。' if evidence
                      else f'{label}：正面增强主图缺少已核实的硬件系列依据。')
        points.append({'id': f'front-{component}-badge', 'label': label,
                       'factIds': [fact['id'] for fact in evidence], 'graphic': asset,
                       'shortText': None, 'reason': reason})
    return points


def validate_slot_content(product, slot, brief, facts, seller_labels=()):
    if any(fact.get('galleryUse') not in ('shared-feature', 'product-evidence') for fact in facts):
        raise ValueError(f'{slot}: use shared features or internal exact-model evidence for Brand image facts')

    copy = brief.get('onImageText')
    if not isinstance(copy, list) or any(not isinstance(label, str) or not label.strip() for label in copy):
        raise ValueError(f'{slot}: provide the actual on-image copy as a list of nonempty labels')
    if slot == 'MAIN-STRICT.jpg' and copy:
        raise ValueError(f'{slot}: Strict cannot have added on-image copy')
    for text in copy:
        if text.strip() not in seller_labels:
            check_gallery_copy(text, slot)

    if slot in ENHANCED_SLOTS:
        claim_ids = {fact['id'] for fact in facts if fact.get('galleryUse') == 'shared-feature'}
        for point in product.get('enhancedSellingPoints') or []:
            if (set(point['assetKinds']) != {'FEATURE_ICON'} or point.get('feature') in CONFIGURATION_ICONS
                    or not set(point['factIds']) <= claim_ids):
                raise ValueError(f'{slot}: {point["id"]} must use a common Brand function and its feature icon')
            check_gallery_copy(point['shortText'], slot)
            if point.get('fallbackText'):
                check_gallery_copy(point['fallbackText'], slot)
    return copy
