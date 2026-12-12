"""Rank image references by category, computer type, slot and brand preference."""
import argparse
import hashlib
import json
from pathlib import Path

DEFAULT_CATALOG = Path(__file__).resolve().parents[1] / 'assets/listing-image-reference-library.json'
CATEGORIES = ('business', 'gaming')
FORM_FACTORS = ('desktop', 'laptop')
COMPUTER_TYPES = {
    'classic-laptop': 'laptop',
    '2-in-1-laptop': 'laptop',
    'all-in-one-desktop': 'desktop',
    'tower-desktop': 'desktop',
    'mini': 'desktop',
}
LEGACY_FORM_FACTORS = {'Business Laptop': 'laptop', 'Gaming Laptop': 'laptop'}
SLOTS = ('MAIN-STRICT.jpg', 'MAIN-ENHANCED-FRONT-CANDIDATE.png',
         'MAIN-ENHANCED-THREE-QUARTER-CANDIDATE.png', *(f'PT{i:02}.png' for i in range(1, 9)))


def load_catalog(path):
    raw = Path(path).read_bytes()
    catalog = json.loads(raw)
    version = catalog.get('schemaVersion')
    if version not in (1, 2, 3) or set(catalog.get('categories', {})) != set(CATEGORIES):
        raise ValueError('Expected a Business/Gaming reference catalog')
    if version >= 2 and set(catalog.get('formFactors', ())) != set(FORM_FACTORS):
        raise ValueError('Catalog must list the desktop and laptop categories')
    typed_catalog = 'computerTypes' in catalog
    if typed_catalog and set(catalog['computerTypes']) != set(COMPUTER_TYPES):
        raise ValueError('Catalog must list the five supported computer types')
    seen = set()
    for item in catalog['entries']:
        entry_id = item['id']
        if not entry_id or entry_id in seen or item['designCategory'] not in CATEGORIES:
            raise ValueError(f'Invalid or duplicate reference: {entry_id}')
        if version >= 2 and item.get('formFactor') not in FORM_FACTORS:
            raise ValueError(f'Invalid or missing form factor for {entry_id}')
        if typed_catalog and COMPUTER_TYPES.get(item.get('computerType')) != item['formFactor']:
            raise ValueError(f'Invalid or inconsistent computer type for {entry_id}')
        if not item['targetSlots'] or not set(item['targetSlots']) <= set(SLOTS):
            raise ValueError(f'Invalid image slot for {entry_id}')
        if any(not item.get(field) for field in ('imageUrl', 'sourcePage', 'reuse', 'storedSha256')):
            raise ValueError(f'Incomplete source or design notes for {entry_id}')
        if version == 3:
            source_brand = item.get('sourceBrand')
            recommendations = item.get('recommendedBrands')
            if not item.get('asin') or not isinstance(source_brand, str) or not source_brand.strip():
                raise ValueError(f'Missing source product or brand for {entry_id}')
            if not isinstance(recommendations, list) or any(
                not isinstance(brand, str) or not brand.strip() for brand in recommendations
            ):
                raise ValueError(f'Invalid recommended brands for {entry_id}')
        seen.add(entry_id)
    return raw, catalog


def entry_form_factor(row):
    return row.get('formFactor') or LEGACY_FORM_FACTORS.get(row.get('referenceDevice'))


def find_references(catalog, category, slot, form_factor=None, brand=None, computer_type=None):
    matches = [row for row in catalog['entries']
               if row['designCategory'] == category and slot in row['targetSlots']
               and (form_factor is None or entry_form_factor(row) == form_factor)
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


def check_sync(paths):
    copies = {role: load_catalog(path) for role, path in paths.items()}
    original, catalog = copies['Drive']
    for role, (raw, _) in copies.items():
        if raw != original:
            raise ValueError(f'{role} catalog bytes differ from the Drive catalog')
    result = {'state': 'REFERENCE_CATALOG_SYNC_VERIFIED', 'sha256': hashlib.sha256(original).hexdigest(),
            'counts': {category: sum(row['designCategory'] == category for row in catalog['entries'])
                       for category in CATEGORIES},
            'formFactorCounts': {
                category: {form: sum(row['designCategory'] == category and entry_form_factor(row) == form
                                     for row in catalog['entries']) for form in FORM_FACTORS}
                for category in CATEGORIES
            }}
    if 'computerTypes' in catalog:
        result['computerTypeCounts'] = {
            category: {kind: sum(row['designCategory'] == category and row['computerType'] == kind
                                 for row in catalog['entries']) for kind in COMPUTER_TYPES}
            for category in CATEGORIES
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    lookup = sub.add_parser('lookup')
    lookup.add_argument('--catalog', type=Path, default=DEFAULT_CATALOG)
    lookup.add_argument('--category', choices=CATEGORIES, required=True)
    lookup.add_argument('--form-factor', choices=FORM_FACTORS)
    lookup.add_argument('--computer-type', choices=COMPUTER_TYPES)
    lookup.add_argument('--brand', help='Target brand used for ranking, such as Dell')
    lookup.add_argument('--slot', choices=SLOTS, required=True)
    sync = sub.add_parser('sync-check')
    for flag in ('drive-copy', 'custom-copy', 'brand-copy'):
        sync.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'lookup':
            _, catalog = load_catalog(args.catalog)
            result = find_references(catalog, args.category, args.slot, args.form_factor,
                                     args.brand, args.computer_type)
        else:
            result = check_sync({'Drive': args.drive_copy, 'Customization GitHub': args.custom_copy,
                                 'Brand GitHub': args.brand_copy})
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(1, str(error) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
