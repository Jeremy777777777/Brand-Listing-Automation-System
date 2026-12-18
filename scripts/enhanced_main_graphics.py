"""Bind the enhanced main images' graphics to verified facts and registry assets."""

from brand_assets import eligible


ENHANCED_SLOTS = ('MAIN-ENHANCED-FRONT-CANDIDATE.png',
                  'MAIN-ENHANCED-THREE-QUARTER-CANDIDATE.png')
LIST_CONTEXT_KEYS = {'verifiedFeatures', 'verifiedSoftwareEntitlements'}
SCREENLESS_TYPES = {'tower-desktop', 'mini'}
EXACT_IDENTITIES = {'cpuModel', 'gpuModel', 'osEdition'}


def graphic_context(facts):
    context = {}
    for fact in facts:
        for key, value in fact.get('graphicContext', {}).items():
            if key in LIST_CONTEXT_KEYS:
                if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                    raise ValueError(f'{fact["id"]}: {key} must be a list of verified values')
                context.setdefault(key, []).extend(value)
            elif key in context and context[key] != value:
                raise ValueError(f'Conflicting graphic applicability facts for {key}')
            else:
                context[key] = value
    return context


def select_graphic(registry, point, context, slot):
    allowed_kinds = point['assetKinds']
    purpose = point.get('purposeBySlot', {}).get(slot)
    candidates = [asset for asset in registry['assets']
                  if asset['kind'] in allowed_kinds
                  and asset.get('status', '').startswith('AVAILABLE_')
                  and (purpose is None or asset.get('purpose') in (None, purpose))
                  and (asset['kind'] != 'FEATURE_ICON'
                       or asset['match'].get('feature') == point.get('feature'))
                  and eligible(asset, context)]
    candidates.sort(key=lambda asset: (asset['kind'] == 'FEATURE_ICON',
                                        -len(EXACT_IDENTITIES.intersection(asset['match'])),
                                        -len(asset['match']), allowed_kinds.index(asset['kind'])))
    if not candidates:
        return None
    asset = candidates[0]
    return {key: asset[key] for key in ('id', 'identity', 'kind', 'path', 'sha256')}


def plan_graphics(registry, points, facts, slot, computer_type, layout, *, require_points=True):
    if not isinstance(layout, str) or not layout.strip():
        raise ValueError(f'{slot}: this angle’s graphic layout is required')
    if require_points and not points:
        raise ValueError(f'{slot}: enhanced selling points are required')
    by_id = {fact['id']: fact for fact in facts}
    rows = []
    point_ids = set()
    asset_ids = set()
    for point in points or []:
        point_id = point['id']
        if not point_id.strip() or point_id in point_ids:
            raise ValueError(f'{slot}: enhanced selling point IDs must be nonempty and unique')
        point_ids.add(point_id)
        if not point['label'].strip() or not point['shortText'].strip() or not point['assetKinds']:
            raise ValueError(f'{point_id}: graphic type, selling point label and short text are required')
        if not point['factIds'] or not set(point['factIds']) <= by_id.keys():
            raise ValueError(f'{slot}: {point_id} needs facts declared for this image')
        if 'FEATURE_ICON' in point['assetKinds'] and not point.get('feature'):
            raise ValueError(f'{point_id}: specify the verified feature for its icon')

        matched_facts = [by_id[fact_id] for fact_id in point['factIds']]
        verified = all(fact['status'] == 'verified' for fact in matched_facts)
        asset = select_graphic(registry, point, graphic_context(matched_facts), slot) if verified else None
        text = None
        if asset and asset['id'] in asset_ids:
            raise ValueError(f'{slot}: graphic {asset["id"]} appears more than once')
        if asset:
            asset_ids.add(asset['id'])
            if asset['id'] not in point.get('textCoveredBy', []):
                text = point['shortText']
        elif verified:
            text = point.get('fallbackText') or point['shortText']
        reason = None
        if not verified:
            reason = '事实待核实，图形和文字暂缓。'
        elif asset is None:
            reason = '库内无匹配图形，使用精简的已核实规格。'
        rows.append({'id': point_id, 'label': point['label'], 'factIds': point['factIds'],
                     'graphic': asset, 'shortText': text, 'reason': reason})

    placement = 'SAFE_AREA' if computer_type in SCREENLESS_TYPES else 'LCD'
    return {'placement': placement, 'layout': layout.strip(), 'sellingPoints': rows}
