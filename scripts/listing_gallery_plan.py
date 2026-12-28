"""Build a preproduction image plan from researched product evidence and the live Drive image index."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from brand_assets import REGISTRY, read as read_brand_registry
from brand_gallery_logo import plan_brand_deliveries
from brand_variation_gallery import (
    plan_front_component_badges, plan_seller_software, validate_slot_content, validate_variation_scope,
)
from enhanced_main_graphics import ENHANCED_SLOTS, SCREENLESS_TYPES, plan_graphics
from listing_image_reference import (
    CATEGORIES, COMPUTER_TYPES, LISTING_INDEX, SLOTS, add_index_argument, find_references, load_index,
)


DEFAULT_POLICY = Path(__file__).resolve().parents[1] / 'assets/listing-gallery-policy.json'
COMMON_ROLES = dict(zip((*SLOTS[:3], 'PT08.png'),
                        ('strict', 'enhanced-front', 'enhanced-angle', 'ports')))
COMMON_CHECKS = {
    'strict': ['纯白背景、完整产品、保持原厂标记，画面无新增营销叠加。'],
    'enhanced-front': ['机身形状和比例准确，带屏产品的新增元素限制在实际屏幕内。'],
    'enhanced-angle': ['使用独立准确视角，带屏产品的新增元素限制在实际屏幕内。'],
    'ports': ['引线逐一对准真实端口，核对方向、数量、类型及各口功能。'],
}
BRAND_RANK = {'recommended': 0, 'same-source': 1, 'cross-brand': 2, 'unclassified': 3}
HINGE_TERMS = {'360': ('帐篷', '翻折', 'tent'), '180': ('平放', '平展', 'lay-flat', 'flat-open')}
# Recognize the excluded Drive folder without publishing its ID.
WALLPAPER_FOLDER_SHA256 = 'cbbb3293991a03c5014d108a2ac6484c970bfdfde9e54fa0c078a049f62d286d'


def lookup_references(catalog, product, slot, brief, *, gaming_index=False):
    reference_slots = brief.get('referenceSlots', [slot])
    if not reference_slots or not set(reference_slots) <= set(SLOTS):
        raise ValueError(f'{slot}: invalid reference catalog slots')
    rows = {}
    for reference_slot in reference_slots:
        for row in find_references(catalog, product['category'], reference_slot, brand=product['brand'],
                                   computer_type=product['computerType']):
            rows.setdefault(row['id'], row)
    terms = tuple(dict.fromkeys(term.strip().casefold() for term in brief.get('referenceTerms', [])))
    if '' in terms:
        raise ValueError(f'{slot}: empty reference matching term')
    hinge_terms = HINGE_TERMS.get(product.get('hinge')) if slot.startswith('MAIN-') else None
    ranked = []
    for row in rows.values():
        notes = ' '.join(str(row.get(field, '')) for field in ('theme', 'reuse')).casefold()
        if hinge_terms and not any(term in notes for term in hinge_terms):
            continue
        matches = [term for term in terms if term in notes]
        if terms and not matches:
            continue
        ranked.append((row, matches))
    ranked.sort(key=lambda candidate: (-len(candidate[1]),
                                       BRAND_RANK[candidate[0]['brandMatch']]))

    # Rank source positions before collapsing aliases so the most relevant source wins.
    unique = {}
    for row, matches in ranked:
        unique.setdefault(row.get('canonicalReferenceId', row['id']), (row, matches))
    ranked = list(unique.values())
    references = [
        {'id': row['id'], 'sourceBrand': row['sourceBrand'], 'imageUrl': row['imageUrl'],
         'sourcePage': row['sourcePage'], 'catalogReuse': row['reuse'], 'catalogSlots': row['targetSlots'],
         'brandMatch': row['brandMatch'], 'matchedTerms': matches,
         **({'theme': row.get('theme'), 'palette': row.get('palette')} if gaming_index else {})}
        for row, matches in ranked[:3]
    ]
    selected = None
    if references:
        selected = {**references[0], 'useFor': brief['referenceUse']}
    return {'catalogSlotsSearched': reference_slots, 'catalogMatches': len(rows),
            'eligibleMatches': len(ranked), 'selected': selected,
            'alternatives': references[1:],
            'fallback': None if selected or gaming_index else brief['referenceFallback']}


def gaming_references(catalog, product, slot, brief, sources):
    """Use the Gaming index for inspiration. Never reuse a wallpaper fallback from an old brief."""
    index = urlsplit(catalog.get('driveIndex', ''))
    if (catalog.get('library') != 'LISTING_IMAGE_REFERENCE_LIBRARY'
            or index._replace(query='', fragment='').geturl().rstrip('/') != LISTING_INDEX):
        raise ValueError('Brand Gaming requires the Listing 图片参考索引 catalog')

    refs = lookup_references(catalog, product, slot, brief, gaming_index=True)
    refs['index'] = LISTING_INDEX
    if slot == SLOTS[0]:
        refs['direction'] = '白底展示真实完整机身及原厂标记，不添加壁纸、场景或营销元素。'
    else:
        refs['direction'] = '参考 Gaming 索引的构图、配色、光感和信息层级，结合本机实物和已核实卖点原创画面。'
        if not refs['selected'] and slot == ENHANCED_SLOTS[1]:
            # A front view can guide the palette but cannot establish the hardware at an angle.
            front = product['slots'].get(ENHANCED_SLOTS[0], {})
            style = lookup_references(catalog, product, ENHANCED_SLOTS[0],
                                      {'referenceTerms': front.get('referenceTerms', []),
                                       'referenceUse': '仅借鉴正面图的配色和光感。'}, gaming_index=True)
            if style['selected']:
                refs['frontStyle'] = style['selected']
        if not refs['selected']:
            refs['fallback'] = ('沿用正面参考的配色和光感，按本机真实斜角重新构图。' if refs.get('frontStyle')
                                else '根据本机真实外观、已核实功能和本图目标独立创作 Gaming 画面。')

    inputs = [brief.get(key, '') for key in ('method', 'graphicLayout', 'referenceUse')]
    if slot in ENHANCED_SLOTS and isinstance(brief.get('oemLogoDesign'), dict):
        inputs.extend(brief['oemLogoDesign'].get(key, '') for key in ('role', 'composition'))
    inputs.extend(source.get('locator', '') for source in sources)
    inputs.extend(ref['imageUrl'] for ref in (refs['selected'], refs.get('frontStyle'), *refs['alternatives']) if ref)
    for value in inputs:
        value = unquote(str(value)).casefold()
        folder_match = any(hashlib.sha256(token.encode()).hexdigest() == WALLPAPER_FOLDER_SHA256
                           for token in re.findall(r'[a-z0-9_-]{20,}', value))
        if ('主图风格图库' in value or folder_match
                or value.strip() == 'spotlight' or any(term in value for term in
                    ('windows spotlight', 'spotlight/', 'spotlight\\', 'spotlight 壁纸', 'spotlight wallpaper'))):
            raise ValueError(f'{slot}: Gaming 请使用 Listing 图片参考索引或原创画面，禁用主图风格图库。')
    return refs


def resolve_facts(ids, product, scopes):
    facts = []
    for fact_id in dict.fromkeys(ids):
        fact = product['facts'][fact_id]
        if fact['scope'] not in scopes:
            raise ValueError(f'{fact_id}: {fact["scope"]} fact does not belong to this configuration')
        if not fact['text'].strip() or not fact['source'].strip():
            raise ValueError(f'{fact_id}: fact text and source are required')
        if fact['status'] not in ('verified', 'pending'):
            raise ValueError(f'{fact_id}: expected verified or pending status')
        facts.append({'id': fact_id, **{key: value for key, value in fact.items() if key != 'graphicContext'}})
    return facts


def resolve_sources(ids, product):
    sources = []
    for source_id in dict.fromkeys(ids):
        source = product['productSources'][source_id]
        if source['status'] not in ('usable', 'review-only', 'missing'):
            raise ValueError(f'{source_id}: expected usable, review-only or missing status')
        if not source['description'].strip() or (source['status'] != 'missing' and not source.get('locator')):
            raise ValueError(f'{source_id}: a description and available source locator are required')
        sources.append({'id': source_id, **source})
    return sources


def build_slot(catalog, product, policy, slot, brief, registry):
    fixed_role = COMMON_ROLES.get(slot) or policy['fixedRoles'].get(slot)
    role = brief.get('role', fixed_role)
    if not role or (fixed_role and role != fixed_role):
        raise ValueError(f'{slot}: expected role {fixed_role or "description"}')
    if 'referenceSlots' in brief and (fixed_role or not set(brief['referenceSlots']) <= set(SLOTS[3:-1])):
        raise ValueError(f'{slot}: alternate reference slots are for flexible supporting pages only')
    gaming = policy.get('gamingIndex', False)
    fields = ['title', 'goal', 'method', 'referenceUse']
    if not gaming:
        fields.append('referenceFallback')
    for field in fields:
        if not brief[field].strip():
            raise ValueError(f'{slot}: {field} is required')
    if not brief['checks'] or any(not condition.strip() for condition in brief['checks']):
        raise ValueError(f'{slot}: slot-specific acceptance checks are required')

    fact_ids = list(brief['factIds'])
    if slot.startswith('MAIN-') and product.get('hinge') in HINGE_TERMS:
        fact_ids.append(product['hingeFactId'])
    facts = resolve_facts(fact_ids, product, policy['allowedFactScopes'])
    sources = resolve_sources(brief['productSourceIds'], product)
    if not facts:
        raise ValueError(f'{slot}: identify the product evidence or explicitly flag a pending fact')
    if role in ('strict', 'base-configuration', 'ports') and any(fact['scope'] == 'option' for fact in facts):
        raise ValueError(f'{slot}: seller options do not belong to this image role')
    feature_only = policy.get('galleryContent') == 'shared-features'
    seller_offer = policy.get('sellerSoftware') if feature_only and slot in ENHANCED_SLOTS else None
    front_policy = policy.get('enhancedFront') if seller_offer and slot == ENHANCED_SLOTS[0] else None
    if feature_only:
        seller_labels = [badge['label'] for badge in seller_offer['badges']] if seller_offer else []
        copy = validate_slot_content(product, slot, brief, facts, seller_labels)

    blockers = list(brief.get('blockers', []))
    blockers.extend(f'待核实事实：{fact["text"]}' for fact in facts if fact['status'] == 'pending')
    blockers.extend(f'产品素材待补：{source["description"]}' for source in sources if source['status'] == 'missing')
    blockers.extend(f'产品素材待核对刊登使用条件：{source["description"]}'
                    for source in sources if source['status'] == 'review-only')
    if role in COMMON_ROLES.values() and not sources:
        blockers.append('缺少对应机身视图或端口原图。')

    checks = [*COMMON_CHECKS.get(role, []), *brief['checks']]
    if slot.startswith('MAIN-') and product.get('hinge') in HINGE_TERMS:
        checks.append('缩略图能看清已核实的翻折或平放姿态，机身结构与同型号证据一致。')
    if gaming:
        references = gaming_references(catalog, product, slot, brief, sources)
        checks.append(references['direction'])
        if slot != SLOTS[0]:
            checks.append('核对参考编号或原创方案。保留本机结构、品牌和图位边界，禁止直接套用参考图及其他产品的配件和参数。')
    else:
        references = lookup_references(catalog, product, slot, brief)
    result = {'slot': slot, 'role': role, 'title': brief['title'], 'goal': brief['goal'],
              'references': references,
              'facts': facts, 'productSources': sources, 'method': brief['method'], 'checks': checks,
              'blockers': blockers}
    if feature_only:
        result['onImageText'] = copy
        checks.append('核对变体共有功能、实际文案和计划中的图形。')
    if slot in ENHANCED_SLOTS:
        graphic_facts = [{**fact, 'graphicContext': product['facts'][fact['id']].get('graphicContext', {})}
                         for fact in facts]
        graphics = plan_graphics(registry, product.get('enhancedSellingPoints'), graphic_facts,
                                 slot, product['computerType'], brief.get('graphicLayout'),
                                 require_points=not front_policy)
        if front_policy:
            points = plan_front_component_badges(registry, graphic_facts, slot)
            graphics['sellingPoints'].extend(points)
            blockers.extend(point['reason'] for point in points if point['reason'])
            result['deliveryFolder'] = front_policy['deliveryFolder']
            checks.append('正面增强主图须有 CPU 和 GPU 系列徽标各一枚，徽标和附加文字均不显示具体型号。')
            checks.append('Microsoft Office 徽标直接融入原背景，去掉素材白底，不加边框或底板。')
        if seller_offer:
            software_facts, software_points = plan_seller_software(registry, seller_offer)
            if front_policy:
                for point in software_points:
                    if point['id'] == 'seller-microsoft-office':
                        point['renderTreatment'] = front_policy['officeTreatment']
            facts.extend(software_facts)
            graphics['sellingPoints'].extend(software_points)
            listed_labels = {text.strip() for text in copy}
            result['onImageText'] = copy + [label for label in seller_labels if label not in listed_labels]
            checks.append('核对 Windows 11 Pro 和 Microsoft Office 两个卖家标识都清晰可读。')
        result['graphicsPlan'] = graphics
        checks.append('逐项核对图形、适用事实和精确短文字。保持图形原比例、图位边界及缩略图可读性。')
    result['status'] = 'REVIEW_REQUIRED' if blockers else 'PLANNED'
    return result


def has_shared_touchscreen(product, front):
    if product['computerType'] in SCREENLESS_TYPES or product['variationScope']['status'] != 'verified':
        return False
    for fact in front['facts']:
        if (fact['status'] == 'verified' and fact['scope'] == 'shared'
                and fact['galleryUse'] == 'shared-feature'):
            context = product['facts'][fact['id']].get('graphicContext', {})
            features = context.get('verifiedFeatures', [])
            if isinstance(features, list) and 'touchscreen' in features:
                return True
    return False


def plan_gift_set_front(product, policy, slots):
    offer = product.get('giftSet')
    front = next((slot for slot in slots if slot['slot'] == ENHANCED_SLOTS[0]), None)
    if offer is None or front is None:
        return None
    if not isinstance(offer, dict) or offer.get('id') != policy['offerId']:
        raise ValueError('giftSet must identify the supported five-piece accessory set')
    source = offer.get('source')
    if offer.get('status') not in ('verified', 'pending') or not isinstance(source, str) or not source.strip():
        raise ValueError('giftSet needs a verified or pending status and supporting offer evidence')
    offer_summary = {'id': offer['id'], 'status': offer['status'], 'source': source.strip()}
    artwork = {}
    if 'variant' in offer:
        variant = offer['variant']
        variants = policy.get('variants', {})
        if not isinstance(variant, str) or variant not in variants:
            raise ValueError(f'giftSet.variant is unsupported: {variant!r}')
        artwork = variants[variant]
        offer_summary['variant'] = variant

    asset_locator = offer.get('assetLocator', artwork.get('referenceAsset', policy['referenceAsset']))
    if not isinstance(asset_locator, str) or not asset_locator.strip():
        raise ValueError('giftSet needs a usable accessory artwork locator')

    blockers = []
    if offer['status'] != 'verified':
        blockers.append('需确认该 Virtual ID 实际附送这套五件赠品。')
    if front['status'] != 'PLANNED':
        blockers.append('标准 Brand 正面增强主图仍待核实，先解决标准版缺项。')

    components = {'accessories': policy['items']}
    if 'stylus' in artwork:
        # A stale locator from the cable set would put the wrong accessory back in the artwork.
        for key, master in [('assetLocator', artwork), ('infoAssetLocator', artwork['infoCard'])]:
            if key in offer and offer[key] != master['referenceAsset']:
                raise ValueError(f'giftSet.{key} conflicts with the approved Stylus Pen artwork')
        if not has_shared_touchscreen(product, front):
            blockers.append('触屏动作需要核实该型号及全部适用变体均有触摸屏。')
        components = {
            'boxedItems': artwork['boxedItems'],
            'stylus': artwork['stylus'],
            'accessories': [*artwork['boxedItems'], artwork['stylus']['item']],
            'fileSuffix': artwork['fileSuffix'],
        }

    suffix = components.get('fileSuffix', '')
    output_stem = f'{product["virtualId"].strip()}_BRAND_MAIN-ENHANCED-FRONT_WITH-GIFT-SET'
    layout_checks = artwork.get('layoutChecks', [
        '保留标准版的画布尺寸、机身大小和位置、屏幕内容及原有标识。',
        '核对五件实物及紧凑位置，触控板、屏幕与主要卖点清晰可见。赠品区无新增名称、标题、价格或边框。',
    ])
    return {
        'sourceSlot': front['slot'],
        'sourceDeliveryFolder': front['deliveryFolder'],
        'requiresApprovedSource': True,
        'deliveryFolder': policy['deliveryFolder'],
        'outputFileName': f'{output_stem}{suffix}.png',
        'writeMode': 'create-only',
        'offer': offer_summary,
        **components,
        'assetLocator': asset_locator.strip(),
        'placement': artwork.get(
            'placement', '实物紧凑置于触控板左侧或右侧的前景。触控板未露出或台式机则放在机身一侧的前景。'
        ),
        'preserveCanvasAndProduct': artwork.get('preserveCanvasAndProduct', True),
        'addedText': [],
        'status': 'REVIEW_REQUIRED' if blockers else 'PLANNED',
        'blockers': blockers,
        'checks': [
            '先生成、审核并保存标准版，再用批准的标准版叠加赠品。',
            *layout_checks,
            '在对应型号的 with gift set 文件夹新增文件，核对标准版和赠品版的独立文件及路径。',
        ],
    }


def gift_info_policy(offer, gift_policy):
    policy = gift_policy['infoCard']
    variant = offer.get('variant')
    brand = offer.get('brand', '')
    if not isinstance(brand, str):
        raise ValueError('giftSet.brand must be a brand name')
    brand = brand.strip().casefold()
    # Legacy offers have the cable set. Only an explicit accessory brand can identify JTD.
    if not variant and offer['status'] == 'verified' and brand == 'jtd':
        variant = 'jtd'
    if variant:
        policy = {**policy, **gift_policy['variants'][variant].get('infoCard', {})}
        if brand and brand != policy['brand'].casefold():
            raise ValueError('giftSet.brand conflicts with giftSet.variant')
    return policy


def gift_info_copy(computer_type, policy):
    copy = policy['copy']
    title = copy['titles'][COMPUTER_TYPES[computer_type]]
    text = [title, copy['softwareHeading'], copy['windowsName']]
    lines = [
        f'主标题「{title}」，软件栏标题「{copy["softwareHeading"]}」。',
        f'两款随附软件分别标为「{copy["windowsName"]}」和「{copy["officeName"]}」。',
    ]
    if policy.get('brand') == 'JTD':
        jtd = copy['jtd']
        text.extend([jtd['windowsReference'], jtd['windowsPrice'], copy['officeName'],
                     jtd['officeReference'], jtd['officePrice'], jtd['accessoryHeading'], jtd['accessoryValue']])
        lines.extend([
            f'左栏保留小字「{jtd["windowsReference"]}」和「{jtd["windowsPrice"]}」。'
            f'右栏保留小字「{jtd["officeReference"]}」和「{jtd["officePrice"]}」，'
            '仅作价格参考，不列为随附软件或订阅价格。',
            f'配件栏合并为一个标题「{jtd["accessoryHeading"]}」，保留「{jtd["accessoryValue"]}」。',
            jtd['layout'],
        ])
    else:
        text.extend([copy['officeName'], copy['accessoryHeading']])
        lines.append(f'配件栏标题「{copy["accessoryHeading"]}」。沿用获批底稿的配件品牌、金额和价格参考小字。')
    text.append(copy['footer'])
    lines.append(f'底部完整显示「{copy["footer"]}」')
    return text, lines


def plan_gift_set_info(product, policy, gift_front):
    asset_locator = product['giftSet'].get('infoAssetLocator', policy['referenceAsset'])
    suffix = gift_front.get('fileSuffix', '')
    blockers = []
    if gift_front['status'] != 'PLANNED':
        blockers.append('先确认并完成本型号的赠品正面主图。')
    if not isinstance(asset_locator, str) or not asset_locator.strip():
        blockers.append('需提供已批准的 Gift Set 介绍图底稿。')
        asset_locator = None
    else:
        asset_locator = asset_locator.strip()

    text, lines = gift_info_copy(product['computerType'], policy)
    removed = '、'.join(f'「{old}」' for old in policy['copy']['remove'])
    lines.extend([
        f'不得残留{removed}，不重复标题或添加终身授权声明。',
        policy['styleReference'],
        '保留原版式、软件图标和标识。按底稿保留' + '、'.join(gift_front['accessories']) + '五件实物和各自的标签。',
    ])
    if policy.get('accessoryCheck'):
        lines.append(policy['accessoryCheck'])
    return {
        'dependsOn': 'giftSetFront',
        'requiresApprovedGiftSetFront': True,
        'deliveryFolder': gift_front['deliveryFolder'],
        'outputFileName': f'{product["virtualId"].strip()}_BRAND_GIFT-SET{suffix}.png',
        'writeMode': 'create-only',
        'assetLocator': asset_locator,
        'accessories': gift_front['accessories'],
        'backgroundPaletteOnly': False,
        'preserve': ['amounts', 'priceReferences', 'logos', 'icons', 'accessories', 'layout', 'modelPalette'],
        'styleReference': policy['styleReference'],
        'onImageText': text,
        'generationPrompt': '\n'.join(['在获批的介绍图底稿上替换旧文案，逐字照排指定的新文案和价格信息。', *lines]),
        'status': 'REVIEW_REQUIRED' if blockers else 'PLANNED',
        'blockers': blockers,
        'checks': [
            '先完成并审核赠品主图，再制作独立的 Gift Set 介绍图。',
            '回读成图，逐项核对以下文案和画面，确保文字完整清晰、无裁切。',
            *lines,
            '在本型号的 with gift set 中新增介绍图，核对两张赠品图的文件和目录，保留原图。',
        ],
    }


def build_plan(catalog, product, project_policy, registry=None, *, brief_dir=None, logo_review=None):
    if product['category'] not in CATEGORIES or product['computerType'] not in COMPUTER_TYPES:
        raise ValueError('Use a supported audience and exact computer type from the shared catalog')
    if not product['virtualId'].strip() or not product['brand'].strip() or not product['model'].strip():
        raise ValueError('Virtual ID, brand and exact model are required')
    configuration_scope = product['configurationScope']
    route = project_policy['configurations'].get(configuration_scope)
    if route is None:
        raise ValueError(f'Configuration scope {configuration_scope} is invalid for {project_policy["project"]}')
    briefs = product['slots']
    requested = product.get('selectedSlots', list(SLOTS))
    if not requested or len(set(requested)) != len(requested) or not set(requested) <= set(SLOTS):
        raise ValueError('Select unique canonical image slots')
    if set(briefs) != set(requested):
        raise ValueError('Provide one slot brief for each requested image')
    if product.get('hinge') not in (None, 'standard', *HINGE_TERMS):
        raise ValueError('Hinge must be standard, 180 or 360')

    if set(requested).intersection(ENHANCED_SLOTS) and registry is None:
        raise ValueError('Enhanced main images require the shared brand asset registry')
    gallery_content = project_policy.get('galleryContent')
    if gallery_content == 'shared-features':
        variation = validate_variation_scope(product)
    slot_policy = {**route, 'galleryContent': gallery_content,
                   'gamingIndex': project_policy['project'] == 'Brand' and product['category'] == 'gaming',
                   'sellerSoftware': project_policy.get('sellerSoftware'),
                   'enhancedFront': project_policy.get('enhancedFront')}
    slots = [build_slot(catalog, product, slot_policy, slot, briefs[slot], registry)
             for slot in SLOTS if slot in briefs]
    if project_policy['project'] != 'Brand' and logo_review is not None:
        raise ValueError('Logo review requires the Brand project policy')
    result = {'schemaVersion': 1, 'project': project_policy['project'], 'virtualId': product['virtualId'],
              'brand': product['brand'], 'model': product['model'], 'category': product['category'],
              'computerType': product['computerType'], 'configurationScope': configuration_scope,
              'deliveryFolder': project_policy['deliveryFolder'], 'slots': slots}
    if gallery_content == 'shared-features':
        result['listingOperatingSystem'] = project_policy['soldOperatingSystem']
        result['variationScope'] = variation
        gift_policy = project_policy.get('giftSetFront')
        if gift_policy:
            gift_front = plan_gift_set_front(product, gift_policy, slots)
            if gift_front:
                result['giftSetFront'] = gift_front
                if gift_policy.get('infoCard'):
                    info_policy = gift_info_policy(product['giftSet'], gift_policy)
                    result['giftSetInfo'] = plan_gift_set_info(product, info_policy, gift_front)
    else:
        result['configuration'] = resolve_facts(product['configurationFactIds'], product, route['allowedFactScopes'])
    if project_policy['project'] == 'Brand':
        plan_brand_deliveries(result, product, brief_dir, logo_review,
                              gift_policy=project_policy.get('giftSetFront'))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brief', required=True, type=Path, help='Researched product and requested slot briefs')
    add_index_argument(parser)
    parser.add_argument('--policy', type=Path, default=DEFAULT_POLICY)
    parser.add_argument('--registry', type=Path, default=Path(__file__).resolve().parents[1] / REGISTRY)
    parser.add_argument('--logo-review', type=Path, help='Check per-slot visual reviews before delivery')
    parser.add_argument('--output', type=Path, help='New JSON plan path, defaults to stdout')
    args = parser.parse_args()
    try:
        catalog = load_index(index_stdin=args.index_stdin)
        brief = json.loads(args.brief.read_text(encoding='utf-8'))
        policy = json.loads(args.policy.read_text(encoding='utf-8'))
        has_enhanced = set(brief['slots']).intersection(ENHANCED_SLOTS)
        registry = read_brand_registry(args.registry) if has_enhanced else None
        review = None
        if args.logo_review:
            review = json.loads(args.logo_review.read_text(encoding='utf-8'))
            if not isinstance(review, dict):
                raise ValueError('Expected a logo review object')
        plan = build_plan(catalog, brief, policy, registry, brief_dir=args.brief.parent, logo_review=review)
        plan['referenceIndex'] = LISTING_INDEX
        plan['indexReadAt'] = catalog['readAt']
        output = json.dumps(plan, ensure_ascii=False, indent=2) + '\n'
        if args.output is None:
            print(output, end='')
        else:
            with args.output.open('x', encoding='utf-8', newline='\n') as handle:
                handle.write(output)
        if args.logo_review:
            failed = [row['slot'] for row in plan['slots']
                      if 'oemLogo' in row and row['oemLogo']['reviewStatus'] != 'PASSED']
            gift = plan.get('giftSetFront', {})
            if 'oemLogo' in gift and gift['oemLogo']['reviewStatus'] != 'PASSED':
                failed.append(gift['outputFileName'])
            if failed:
                parser.exit(1, 'OEM logo review required: ' + ', '.join(failed) + '\n')
            delivery = plan['withLogo']
            if 'baseGallery' in review and delivery['status'] not in ('READY_FOR_UPLOAD', 'NOT_APPLICABLE'):
                parser.exit(1, 'With logo delivery blocked: ' + ', '.join(delivery['blockers']) + '\n')
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
