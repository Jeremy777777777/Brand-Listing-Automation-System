"""Read the shared Google Sheets image index for a single lookup or gallery plan."""

import argparse
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import os
import re
import sys
from urllib.parse import urlencode

SPREADSHEET_ID = '1kLrvpKyQnSODbkmOX-5gw078tTi7cFv41DaZCeTSBcU'
LISTING_INDEX = f'https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit'
TAB = '图片索引'
HEADERS = ('参考编号', '分类', '机型类别', '来源品牌', '推荐品牌', '图位 / 主题', '视觉方向',
           '可复用做法', '图库图片', 'Amazon 来源', '像素', 'targetSlots', 'canonicalReferenceId', 'storedSha256')
CATEGORIES = ('business', 'gaming')
FORM_FACTORS = ('desktop', 'laptop')
TYPES = {'Classic Laptop': 'classic-laptop', '2-in-1 Laptop': '2-in-1-laptop',
         'All-in-One Desktop': 'all-in-one-desktop', 'Tower Desktop': 'tower-desktop', 'Mini PC': 'mini'}
COMPUTER_TYPES = {kind: 'laptop' if kind.endswith('-laptop') else 'desktop' for kind in TYPES.values()}
SLOTS = ('MAIN-STRICT.jpg', 'MAIN-ENHANCED-FRONT-CANDIDATE.png',
         'MAIN-ENHANCED-THREE-QUARTER-CANDIDATE.png', *(f'PT{i:02}.png' for i in range(1, 9)))


def _fetch_sheet():
    """Use a fixed origin. Never forward bearer credentials on redirects or log response bodies."""
    token = os.getenv('GOOGLE_SHEETS_ACCESS_TOKEN', '').strip()
    if not token:
        raise ValueError('图片索引需要只读 Sheets 授权或本次 Drive 连接器读取结果 (--index-stdin)')
    if not token.isascii() or not token.isprintable() or ' ' in token:
        raise ValueError('Sheets 授权格式无效')
    query = urlencode({'ranges': f"'{TAB}'!A4:N", 'valueRenderOption': 'FORMULA', 'majorDimension': 'ROWS'})
    conn = HTTPSConnection('sheets.googleapis.com', timeout=30)
    try:
        conn.request('GET', f'/v4/spreadsheets/{SPREADSHEET_ID}/values:batchGet?{query}',
                     headers={'Authorization': f'Bearer {token}', 'Cache-Control': 'no-cache'})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f'图片索引读取失败 (Sheets HTTP {response.status})')
        data = json.loads(response.read())
    except (OSError, HTTPException, json.JSONDecodeError, UnicodeError):
        raise ValueError('图片索引读取失败，请检查 Google Sheets 连接和权限') from None
    finally:
        conn.close()
    if not isinstance(data, dict):
        raise ValueError('Google Sheets 返回了无效的图片索引')
    data['readAt'] = datetime.now(timezone.utc).isoformat()
    return data


def _url(value):
    # Accept the existing literal HYPERLINK formulas. Never evaluate arbitrary formulas.
    match = re.fullmatch(r'=HYPERLINK\(\s*"([^"]+)"\s*[,;]\s*"[^"]*"\s*\)', value, re.I)
    return match[1] if match else value


def _row(values, number):
    if (not isinstance(values, list) or len(values) != len(HEADERS)
            or not all(isinstance(v, str) and (v.strip() or i == 4) for i, v in enumerate(values))):
        raise ValueError(f'图片索引第 {number} 行缺少字段')
    (ref, category, label, brand, recommended, theme, palette, reuse, image, source,
     dimensions, slots, canonical, sha) = (v.strip() for v in values)
    identity = re.fullmatch(r'([A-Z0-9]{10})-([0-9]{2,})', ref)
    image, source = _url(image), _url(source)
    drive = re.fullmatch(r'https://drive\.google\.com/file/d/([\w-]+)/view(?:\?[^\s"]*)?', image)
    page = re.fullmatch(r'https://www\.amazon\.com/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})/?(?:\?[^\s"]*)?', source)
    size = re.fullmatch(r'([1-9]\d*)\s*×\s*([1-9]\d*)', dimensions)
    targets = [s.strip() for s in slots.split(',')]
    if (not identity or not int(identity[2]) or ref != f'{identity[1]}-{int(identity[2]):02d}'
            or category not in CATEGORIES or label not in TYPES or not size or not drive or not page
            or page[1] != identity[1] or not re.fullmatch(r'[0-9a-f]{64}', sha)
            or len(set(targets)) != len(targets) or not set(targets) <= set(SLOTS)):
        raise ValueError(f'图片索引第 {number} 行的编号、分类、图位、尺寸、链接或校验值无效')
    kind = TYPES[label]
    return {'id': ref, 'asin': identity[1], 'sourceGalleryPosition': int(identity[2]),
            'designCategory': category, 'computerType': kind, 'formFactor': COMPUTER_TYPES[kind],
            'sourceBrand': brand, 'recommendedBrands': [b.strip() for b in re.split('[,，、]', recommended) if b.strip()],
            'theme': theme, 'palette': palette, 'reuse': reuse, 'imageUrl': image, 'sourcePage': source,
            'width': int(size[1]), 'height': int(size[2]), 'targetSlots': targets,
            'canonicalReferenceId': canonical, 'driveFileId': drive[1], 'storedSha256': sha}


def parse_index(data):
    """Validate a complete read before applying any filters, even for a single-slot plan."""
    if not isinstance(data, dict) or data.get('spreadsheetId') != SPREADSHEET_ID:
        raise ValueError('图片索引的 Google 表格 ID 不匹配')
    try:
        at = datetime.fromisoformat(data['readAt'].replace('Z', '+00:00'))
        age = (datetime.now(timezone.utc) - at).total_seconds()
    except (AttributeError, KeyError, TypeError, ValueError):
        raise ValueError('图片索引缺少有效的读取时间') from None
    if not -30 <= age <= 300:
        raise ValueError('图片索引读取时间已过期或异常，请重新读取')
    ranges = data.get('valueRanges')
    if not isinstance(ranges, list) or len(ranges) != 1 or not isinstance(ranges[0], dict):
        raise ValueError('需要本次完整的图片索引范围')
    block = ranges[0]
    extent = re.fullmatch(rf"(?:'{TAB}'|{TAB})!A4:N(\d+)", str(block.get('range')))
    rows = block.get('values')
    if (not extent or int(extent[1]) != data.get('gridRows', int(extent[1]))
            or block.get('majorDimension', 'ROWS') != 'ROWS' or not isinstance(rows, list)
            or not rows or rows[0] != list(HEADERS) or len(rows) > int(extent[1]) - 3):
        raise ValueError('图片索引范围或表头异常，需要从 A4 到 N 列末行的完整读取结果')
    entries = {}
    for n, values in enumerate(rows[1:], 5):
        if isinstance(values, list) and all(v == '' for v in values):
            continue
        row = _row(values, n)
        if row['id'] in entries:
            raise ValueError(f'图片索引第 {n} 行的参考编号重复')
        entries[row['id']] = row
    if not entries:
        raise ValueError('图片索引为空，无法选择参考图')
    # Reused rows keep their own source and category. Their file must resolve to one original.
    owners = {}
    for row in entries.values():
        key = row['canonicalReferenceId']
        owner = entries.get(key)
        if (not owner or owner['canonicalReferenceId'] != key
                or any(owner[k] != row[k] for k in ('driveFileId', 'storedSha256', 'width', 'height'))
                or any(owners.setdefault((k, row[k]), key) != key for k in ('driveFileId', 'storedSha256'))):
            raise ValueError(f"图片索引 {row['id']} 的共用原图编号、链接、尺寸或校验值不一致")
    return {'library': 'LISTING_IMAGE_REFERENCE_LIBRARY', 'driveIndex': LISTING_INDEX,
            'readAt': data['readAt'], 'entries': list(entries.values())}


def load_index(*, index_stdin=False):
    if not index_stdin:
        return parse_index(_fetch_sheet())
    try:
        data = json.load(getattr(sys.stdin, 'buffer', sys.stdin))
    except (ValueError, OSError):
        raise ValueError('未收到本次 Drive 连接器的有效图片索引 JSON') from None
    if not isinstance(data, dict) or not isinstance(data.get('gridRows'), int):
        raise ValueError('请提供本次连接器读取的表格行数 gridRows')
    return parse_index(data)


def find_references(catalog, category, slot, form_factor=None, brand=None, computer_type=None):
    matches = [row for row in catalog['entries']
               if row['designCategory'] == category and slot in row['targetSlots']
               and (form_factor is None or row['formFactor'] == form_factor)
               and (computer_type is None or row.get('computerType') == computer_type)]
    if not brand or not brand.strip():
        return matches

    target = brand.strip().casefold()
    ranked = ([], [], [])
    for row in matches:
        recommended = {value.strip().casefold() for value in row.get('recommendedBrands', ())}
        if target in recommended:
            ranked[0].append(dict(row, brandMatch='recommended'))
        elif target == row.get('sourceBrand', '').strip().casefold():
            ranked[1].append(dict(row, brandMatch='same-source'))
        else:
            ranked[2].append(dict(row, brandMatch='cross-brand' if row.get('sourceBrand') else 'unclassified'))
    return [row for group in ranked for row in group]


def add_index_argument(parser):
    parser.add_argument('--index-stdin', action='store_true',
                        help='Read a fresh Google Drive connector response from stdin instead of calling Sheets directly')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    lookup = sub.add_parser('lookup')
    lookup.add_argument('--category', choices=CATEGORIES, required=True)
    lookup.add_argument('--slot', choices=SLOTS, required=True)
    lookup.add_argument('--form-factor', choices=FORM_FACTORS)
    lookup.add_argument('--computer-type', choices=tuple(COMPUTER_TYPES))
    lookup.add_argument('--brand')
    add_index_argument(lookup)
    add_index_argument(sub.add_parser('check', help='Validate the live index and count positions and images'))
    args = parser.parse_args()
    try:
        catalog = load_index(index_stdin=args.index_stdin)
        if args.command == 'lookup':
            result = find_references(catalog, args.category, args.slot, args.form_factor, args.brand, args.computer_type)
        else:
            rows = catalog['entries']
            unique = len({row['driveFileId'] for row in rows})
            result = {'driveIndex': LISTING_INDEX, 'readAt': catalog['readAt'], 'positions': len(rows),
                      'uniqueImages': unique, 'reusedPositions': len(rows) - unique}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
