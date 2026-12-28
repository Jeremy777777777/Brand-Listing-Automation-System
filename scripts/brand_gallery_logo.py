"""Plan the computer manufacturer's mark and check per-image visual review records."""

import hashlib
import io
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

from enhanced_main_graphics import ENHANCED_SLOTS, SCREENLESS_TYPES


PT_PLACEMENTS = {
    'BRAND_AREA': '品牌区',
    'PRODUCT_IDENTITY': '产品名称旁',
    'FEATURE_HEADER': '功能标题旁',
}

MAIN_LOGO_BACKGROUND = (
    '用透明底整机 Logo 自然融入屏幕，保留标志周围、字间和镂空处的原有纹理及明暗。'
    '禁止在 Logo 背后另加黑印、暗色底板、投影、暗晕或局部压暗。保留原稿中的黑色和背景本身的深色。'
    '对比度不足时调整位置或选用品牌认可的深浅色版本。对照底图检查原尺寸及缩略图，逐张确认 noDarkBacking。'
)


def verified_image(record, directory, *, master=False):
    """Bind the review to the original bytes. Brand identity is checked visually."""
    path = record.get('path')
    if not isinstance(path, str) or not path.strip():
        return False
    try:
        raw = (directory / path).read_bytes()
        if not raw or hashlib.sha256(raw).hexdigest() != record.get('sha256'):
            return False
        if master and path.lower().endswith('.svg'):
            return ElementTree.fromstring(raw).tag.rsplit('}', 1)[-1] == 'svg'
        try:
            from PIL import Image
        except ImportError as error:
            raise ValueError('Install Pillow to verify Brand gallery artwork') from error
        with Image.open(io.BytesIO(raw)) as image:
            if not master and image.format not in ('PNG', 'JPEG'):
                return False
            image.verify()
        return True
    except (OSError, ValueError, SyntaxError, ElementTree.ParseError):
        return False


def matches_brand(record, brand):
    name = record.get('brand')
    return isinstance(name, str) and name.strip().casefold() == brand.casefold()


def design_description(value):
    """Require a description, without prescribing a layout or design vocabulary."""
    if not isinstance(value, str):
        return False
    words = ''.join(c for c in value.casefold() if c.isalpha())
    return words not in {
        '', 'ok', 'pass', 'passed', 'yes', 'no', 'true', 'false', 'na', 'none', 'tbd',
        'lcd', 'logo', 'visible', 'integrated', '是', '否', '通过', '已通过', '已融合',
        '待定', '已放置', '可见', '清晰可见', 'logo可见', 'logo清晰可见',
    }


def check_review(review, logo, directory):
    if not isinstance(review, dict):
        return '缺少本图的整机品牌 Logo 成图复核记录。'
    if (not matches_brand(review, logo['brand']) or review.get('logoSha256') != logo['sha256']
            or review.get('placement') != logo['placement']):
        return '成图复核的整机品牌、Logo 原稿或实际位置与计划不符。'
    if (review.get('visible') is not True or type(review.get('addedCount')) is not int
            or review['addedCount'] != 1):
        return '成图须额外完整显示一枚清晰可见的整机品牌 Logo。'
    if logo['placement'] == 'LCD':
        if review.get('designIntegrated') is not True:
            return '必须看图确认 Logo 融入增强主图整体构图。仅贴放一枚可见标识不能通过。'
        if review.get('noDarkBacking') is not True:
            return '请对照底图复核整机 Logo，去除额外黑印、暗底和暗晕后再确认 noDarkBacking 为 true。'
        if not design_description(review.get('integrationEvidence')):
            return '请在 integrationEvidence 中说明成图上 Logo 与背景、卖点或视觉焦点的具体关系。'
    if review.get('sha256') == logo['sha256'] or not verified_image(review, directory):
        return 'Logo 复核的成图缺失、无效或已修改，请重新查看并复核当前文件。'
    return None


def record_approval(logo, review):
    logo.update(reviewStatus='PASSED', imagePath=review['path'], imageSha256=review['sha256'])
    if logo['placement'] == 'LCD':
        logo.update(designIntegrated=True, noDarkBacking=True,
                    integrationEvidence=review['integrationEvidence'].strip())


def measure_gift_frame(image):
    """Measure the whole visible group on white, including a detached gift box."""
    from PIL import Image, ImageChops

    if 'A' in image.getbands() or 'transparency' in image.info:
        image = Image.alpha_composite(Image.new('RGBA', image.size, 'white'), image.convert('RGBA'))
    red, green, blue = image.convert('RGB').split()
    # Ignore near-white antialiasing and faint shadows, including hidden RGB in transparent pixels.
    darkest = ImageChops.darker(ImageChops.darker(red, green), blue)
    bounds = darkest.point(lambda value: 255 if value < 242 else 0).getbbox()
    if not bounds:
        return None
    width, height = image.size
    x0, y0, x1, y1 = bounds
    margins = dict(left=100 * x0 / width, right=100 * (width - x1) / width,
                   top=100 * y0 / height, bottom=100 * (height - y1) / height)
    fill = max(100 * (x1 - x0) / width, 100 * (y1 - y0) / height)
    offset = max(abs(margins['left'] - margins['right']), abs(margins['top'] - margins['bottom'])) / 2
    return dict(fillPercent=round(fill, 3), centerOffsetPercent=round(offset, 3),
                marginPercent={side: round(value, 3) for side, value in margins.items()})


def check_gift_frame(review, directory, framing):
    """Only inspect the reviewed PNG. Keep the base gallery and all image files unchanged."""
    from PIL import Image

    try:
        raw = (directory / review['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != review['sha256']:
            return '礼盒主图已变更，请重新复核。'
        with Image.open(io.BytesIO(raw)) as image:
            if image.format != 'PNG':
                return '请使用实际的礼盒正面 PNG。'
            measured = measure_gift_frame(image)
    except (OSError, ValueError, SyntaxError):
        return '无法读取礼盒主图，请重新导出 PNG。'
    if not measured:
        return '白底中未检测到电脑和赠品，请检查礼盒主图。'
    framing['measured'] = measured
    low, high = framing['targetFillPercent']
    fill = measured['fillPercent']
    margin = min(measured['marginPercent'].values())
    offset = measured['centerOffsetPercent']
    if (not low <= fill <= high or margin < framing['minMarginPercent']
            or offset > framing['maxCenterOffsetPercent']):
        return (f'礼盒主图占比 {fill:g}%，最窄白边 {margin:g}%，中心偏差 {offset:g}%。'
                + framing['instruction'])
    return None


def apply_gift_logo_check(gift, slots, brief_dir, logo_review, gift_policy):
    """Reuse the standard front's logo artwork, never its final-image approval."""
    front = next(row for row in slots if row['slot'] == gift['sourceSlot'])
    source = front.get('oemLogo')
    if source is None:
        return  # Screenless main images have no added display logo.

    plan_fields = ('required', 'brand', 'placement', 'path', 'sha256', 'design', 'backgroundRule')
    logo = {key: source[key] for key in plan_fields if key in source}
    gift['oemLogo'] = logo
    gift['checks'].append(logo['backgroundRule'])
    if 'stylus' not in gift:
        if not gift_policy or 'withLogoFraming' not in gift_policy:
            raise ValueError('Brand gift logo review requires giftSetFront.withLogoFraming in the gallery policy')
        framing = logo['framing'] = dict(gift_policy['withLogoFraming'])
        low, high = framing['targetFillPercent']
        framing['instruction'] = (
            f'仅调整 with logo 礼盒正面副本。电脑和赠品整体等比缩放并居中，宽、高占比取较大值，目标 {low}–{high}%。'
            f'每边至少留白 {framing["minMarginPercent"]}%，横纵中心偏差各不超过 {framing["maxCenterOffsetPercent"]}%。'
            '保留原画布尺寸和短边自然留白，勿拉伸或裁掉机身、礼盒、文字或标识。'
        )
        gift['checks'].append(framing['instruction'])
    gift['checks'].append(f'单独复核 with logo 中的赠品主图。屏内须完整保留一枚 {logo["brand"]} 整机品牌 Logo，'
                          '不得被赠品盒或触控笔遮挡、重复添加或用配件标识替代。')
    gift['checks'].append('查看叠加赠品后的最终 PNG，独立判断 Logo 与屏内主视觉、卖点和赠品的构图关系。'
                          '若赠品打乱视觉层次，调整合成后重新复核，不能沿用标准版结论。')
    if front['status'] != 'PLANNED':
        if gift['status'] == 'PLANNED':
            gift['blockers'].append('请先解决标准正面 Logo 副本的审核缺项。')
            gift['status'] = 'REVIEW_REQUIRED'
        logo['reviewStatus'] = 'REVIEW_REQUIRED'
        return
    if logo_review is None:
        logo['reviewStatus'] = 'PENDING'
        return

    review = logo_review['slots'].get(gift['outputFileName'])
    failure = check_review(review, logo, Path(brief_dir or '.'))
    if not failure:
        # Allow version suffixes, but keep the introduction card and other variants out of this review.
        expected = Path(gift['outputFileName']).stem.casefold()
        actual = Path(review['path'])
        stem = actual.stem.casefold()
        if (actual.suffix.casefold() != '.png' or not stem.startswith(expected)
                or ('_stylus-pen' in stem) != ('_stylus-pen' in expected)):
            failure = '请复核对应版本的 WITH-GIFT-SET 加强正面主图 PNG。'
        elif any(review['sha256'] == row.get('oemLogo', {}).get('imageSha256') for row in slots):
            failure = '赠品主图须复核叠加赠品后的独立成图，不能沿用标准主图或附图文件。'
        elif 'framing' in logo:
            failure = check_gift_frame(review, Path(brief_dir or '.'), logo['framing'])
    if failure:
        gift['blockers'].append(failure)
        gift['status'] = logo['reviewStatus'] = 'REVIEW_REQUIRED'
    else:
        record_approval(logo, review)


def apply_logo_checks(product, slots, brief_dir, logo_review):
    """Run after planning the requested slots and before deriving gift variants."""
    directory = Path(brief_dir or '.')
    brand = product['brand'].strip()
    master = product.get('oemLogo')
    required = []
    for row in slots:
        slot = row['slot']
        enhanced = slot in ENHANCED_SLOTS and product['computerType'] not in SCREENLESS_TYPES
        if slot.startswith('PT') or enhanced:
            required.append(row)
        elif 'oemLogoPlacement' in product['slots'][slot]:
            raise ValueError(f'{slot}: no added OEM logo placement on Strict or screenless main images')
    if logo_review is not None and (not isinstance(logo_review, dict)
                                    or logo_review.get('virtualId') != product['virtualId']
                                    or not isinstance(logo_review.get('slots'), dict)):
        raise ValueError('Logo review requires the matching virtualId and a slots object')
    if not required:
        return

    valid_master = (isinstance(master, dict) and master.get('status') == 'verified'
                    and matches_brand(master, brand) and verified_image(master, directory, master=True))
    reviews = logo_review['slots'] if logo_review is not None else {}
    images = Counter()
    for row in required:
        review = reviews.get(row['slot'])
        if isinstance(review, dict) and isinstance(review.get('sha256'), str):
            images[review['sha256']] += 1
    for row in required:
        slot = row['slot']
        brief = product['slots'][slot]
        enhanced = slot in ENHANCED_SLOTS
        placement = brief.get('oemLogoPlacement', 'LCD' if enhanced else None)
        logo = {'required': True, 'brand': brand, 'placement': placement, 'reviewStatus': 'PENDING'}
        row['oemLogo'] = logo
        issues = []
        if valid_master:
            logo.update(path=master['path'], sha256=master['sha256'])
        else:
            issues.append(f'需核实 {brand} 整机品牌 Logo 的原稿、品牌、文件路径和 SHA256。')
        if enhanced:
            logo['backgroundRule'] = MAIN_LOGO_BACKGROUND
            row['checks'].append(MAIN_LOGO_BACKGROUND)
            design = brief.get('oemLogoDesign')
            if not (isinstance(design, dict) and design_description(design.get('role'))
                    and design_description(design.get('composition'))):
                issues.append('请在 oemLogoDesign 中说明品牌 Logo 的视觉作用（role）以及如何融入本图构图（composition）。')
            else:
                logo['design'] = {key: design[key].strip() for key in ('role', 'composition')}
            # Keep the maker's logo independent of the existing hardware/software selling points.
            row['graphicsPlan']['oemLogo'] = (
                {'brand': brand, 'placement': 'LCD', 'path': master['path'], 'sha256': master['sha256'],
                 'design': logo.get('design'), 'backgroundRule': MAIN_LOGO_BACKGROUND}
                if valid_master else None
            )
            if placement != 'LCD':
                issues.append('加强主图的整机品牌 Logo 必须完全位于实际屏幕内。')
            instruction = '在实际 LCD 内按当前视角排版，不能越过屏幕边缘。'
            row['checks'].append('按本机风格和视角设计 Logo 的视觉作用。位置、大小、对齐及组合方式自由。'
                                 '在原图和缩略图中核对 Logo 与背景、卖点的视觉层次，生硬贴标须重新设计。')
        else:
            area = PT_PLACEMENTS.get(placement) if isinstance(placement, str) else None
            if not area:
                issues.append('附图须指定整机品牌 Logo 的 oemLogoPlacement：' + '、'.join(PT_PLACEMENTS))
            instruction = f'融入{area or "待定位置"}，作为次要标识，避开产品、卖点和端口引线。'
        row['checks'].append(f'在 with logo 副本上保留或添加一枚独立的 {brand} 整机品牌 Logo，{instruction}'
                             '保持原色、比例及缩略图可读性。保留机身原标，机身标记、文字、配件和软硬件徽标均不能替代。')
        if logo_review is not None and not issues:
            review = reviews.get(slot)
            failure = check_review(review, logo, directory)
            if failure:
                issues.append(failure)
            elif images[review['sha256']] > 1:
                issues.append('多个图位使用同一张成图，请逐张核对实际文件和 Logo。')
            else:
                record_approval(logo, review)
        if issues:
            row['blockers'].extend(issues)
            row['status'] = 'REVIEW_REQUIRED'
            logo['reviewStatus'] = 'REVIEW_REQUIRED'


def logo_output_name(virtual_id, key, source_path, reviewed_path):
    """Keep distinct source variants and give each an independent, stable delivery name."""
    stem = Path(key).stem
    if key in ENHANCED_SLOTS or (key.startswith('PT') and key[2:4].isdigit()):
        stem = f'{virtual_id.strip()}_BRAND_{stem.removesuffix("-CANDIDATE")}'
        source = Path(source_path).stem if source_path else ''
        if (source.startswith(stem + '_') and '_WITH-LOGO' not in source.upper()
                and '_WITH-GIFT-SET' not in source.upper()):
            stem = source
        elif key == ENHANCED_SLOTS[0]:
            stem += '_WITH-OFFICE'
    suffix = Path(reviewed_path).suffix.lower() if reviewed_path else '.png'
    return f'{stem}_WITH-LOGO{suffix}'


def plan_brand_deliveries(plan, product, brief_dir, review, *, gift_policy=None):
    """Freeze the original gallery before adding any second-pass OEM instructions."""
    slots = plan['slots']
    gift = plan.get('giftSetFront')
    rows = [(row['slot'], row) for row in slots]
    for field in ('giftSetFront', 'giftSetInfo'):
        if field in plan:
            row = plan[field]
            rows.append((row['outputFileName'], row))
    originals = [
        dict(key=key, deliveryFolder=row.get('deliveryFolder', plan['deliveryFolder']),
             status=row['status'], checks=list(row['checks']), blockers=list(row['blockers']))
        for key, row in rows
    ]
    plan['baseGallery'] = dict(addOemLogo=False, items=originals)
    apply_logo_checks(product, slots, brief_dir, review)
    if gift:
        apply_gift_logo_check(gift, slots, brief_dir, review, gift_policy)

    # A review can still be run in isolation. Only the full base inventory unlocks delivery.
    sources = review.get('baseGallery') if review is not None else None
    if review is not None and 'baseGallery' in review and not isinstance(sources, dict):
        raise ValueError('baseGallery must be keyed by slot or gift file name')
    directory = Path(brief_dir or '.')
    blockers, items, paths = [], [], set()
    for base in originals:
        key = base['key']
        if base['status'] != 'PLANNED':
            blockers.append(f'{key}: 基础图计划仍待核实')
        if sources is None:
            continue
        record = sources.get(key)
        if (not isinstance(record, dict) or record.get('approved') is not True
                or not verified_image(record, directory)):
            blockers.append(f'{key}: 基础图缺失、已变更或未验收')
            continue
        path = (directory / record['path']).resolve()
        if (path in paths or 'with logo' in (part.casefold() for part in path.parts)
                or '_with-logo' in path.stem.casefold()):
            blockers.append(f'{key}: 须使用独立的基础图原件')
        paths.add(path)
        base.update(path=record['path'], sha256=record['sha256'])

    for base, (key, row) in zip(originals, rows):
        logo = row.get('oemLogo')
        if not logo:
            continue
        final = logo.get('imagePath')
        if final and (directory / final).resolve() in paths:
            blockers.append(f'{key}: Logo 成图与基础图路径重叠')
        if logo['reviewStatus'] != 'PASSED':
            blockers.append(f'{key}: Logo 副本须单独复核')
        items.append(dict(reviewKey=key, sourceFolder=base['deliveryFolder'],
                          outputFileName=logo_output_name(product['virtualId'], key, base.get('path'), final),
                          reviewStatus=logo['reviewStatus']))
        for field in ('framing', 'backgroundRule'):
            if field in logo:
                items[-1][field] = logo[field]
    if not items:
        status = 'NOT_APPLICABLE'
    elif sources is None:
        status = 'WAITING_FOR_BASE'
    else:
        status = 'REVIEW_REQUIRED' if blockers else 'READY_FOR_UPLOAD'
    plan['withLogo'] = dict(deliveryFolder=plan['deliveryFolder'].rstrip('/') + '/with logo',
                            dependsOn='baseGallery', preserveOriginals=True,
                            retention='latest-verified-per-slot-and-variant', status=status,
                            items=items, blockers=blockers)
