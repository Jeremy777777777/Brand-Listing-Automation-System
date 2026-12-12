"""Validate buyer-facing Brand gallery content for reuse across configurations."""

import re

from enhanced_main_graphics import ENHANCED_SLOTS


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


def validate_slot_content(product, slot, brief, facts):
    if any(fact.get('galleryUse') not in ('shared-feature', 'product-evidence') for fact in facts):
        raise ValueError(f'{slot}: use shared features or internal exact-model evidence for Brand image facts')

    copy = brief.get('onImageText')
    if not isinstance(copy, list) or any(not isinstance(label, str) or not label.strip() for label in copy):
        raise ValueError(f'{slot}: provide the actual on-image copy as a list of nonempty labels')
    if slot == 'MAIN-STRICT.jpg' and copy:
        raise ValueError(f'{slot}: Strict cannot have added on-image copy')
    for text in copy:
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
