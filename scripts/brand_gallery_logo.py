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


def check_review(review, logo, directory):
    if not isinstance(review, dict):
        return '缺少本图的整机品牌 Logo 成图复核记录。'
    if (not matches_brand(review, logo['brand']) or review.get('logoSha256') != logo['sha256']
            or review.get('placement') != logo['placement']):
        return '成图复核的整机品牌、Logo 原稿或实际位置与计划不符。'
    if (review.get('visible') is not True or type(review.get('addedCount')) is not int
            or review['addedCount'] != 1):
        return '成图须额外完整显示一枚清晰可见的整机品牌 Logo。'
    if review.get('sha256') == logo['sha256'] or not verified_image(review, directory):
        return 'Logo 复核的成图缺失、无效或已修改，请重新查看并复核当前文件。'
    return None


def apply_gift_logo_check(gift, slots, brief_dir, logo_review):
    """Reuse the standard front's logo artwork, never its final-image approval."""
    front = next(row for row in slots if row['slot'] == gift['sourceSlot'])
    source = front.get('oemLogo')
    if source is None:
        return  # Screenless main images have no added display logo.

    logo = {key: source[key] for key in ('required', 'brand', 'placement', 'path', 'sha256') if key in source}
    gift['oemLogo'] = logo
    gift['checks'].append(f'单独复核赠品主图。屏内须完整保留一枚 {logo["brand"]} 整机品牌 Logo，'
                          '不得被赠品盒或触控笔遮挡、重复添加或用配件标识替代。')
    if front['status'] != 'PLANNED':
        # The gift planner already recorded the dependency on the blocked standard front.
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
    if failure:
        gift['blockers'].append(failure)
        gift['status'] = logo['reviewStatus'] = 'REVIEW_REQUIRED'
    else:
        logo.update(reviewStatus='PASSED', imagePath=review['path'], imageSha256=review['sha256'])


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
            # Keep the maker's logo independent of the existing hardware/software selling points.
            row['graphicsPlan']['oemLogo'] = (
                {'brand': brand, 'placement': 'LCD', 'path': master['path'], 'sha256': master['sha256']}
                if valid_master else None
            )
            if placement != 'LCD':
                issues.append('加强主图的整机品牌 Logo 必须完全位于实际屏幕内。')
            instruction = '在实际 LCD 内按当前视角排版，不能越过屏幕边缘。'
        else:
            area = PT_PLACEMENTS.get(placement) if isinstance(placement, str) else None
            if not area:
                issues.append('附图须指定整机品牌 Logo 的 oemLogoPlacement：' + '、'.join(PT_PLACEMENTS))
            instruction = f'融入{area or "待定位置"}，作为次要标识，避开产品、卖点和端口引线。'
        row['checks'].append(f'额外放置一枚 {brand} 整机品牌 Logo，{instruction}'
                             '保持原色、比例及缩略图可读性。保留机身原标，机身标记、文字、配件和软硬件徽标均不能替代。')
        if logo_review is not None and not issues:
            review = reviews.get(slot)
            failure = check_review(review, logo, directory)
            if failure:
                issues.append(failure)
            elif images[review['sha256']] > 1:
                issues.append('多个图位使用同一张成图，请逐张核对实际文件和 Logo。')
            else:
                logo.update(reviewStatus='PASSED', imagePath=review['path'], imageSha256=review['sha256'])
        if issues:
            row['blockers'].extend(issues)
            row['status'] = 'REVIEW_REQUIRED'
            logo['reviewStatus'] = 'REVIEW_REQUIRED'
