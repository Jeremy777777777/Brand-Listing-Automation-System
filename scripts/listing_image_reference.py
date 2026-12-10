"""Find category/slot references and verify byte-identical catalog mirrors."""
import argparse
import hashlib
import json
from pathlib import Path

DEFAULT_CATALOG = Path(__file__).resolve().parents[1] / 'assets/listing-image-reference-library.json'
CATEGORIES = ('business', 'gaming')
SLOTS = ('MAIN-STRICT.jpg', 'MAIN-ENHANCED-FRONT-CANDIDATE.png',
         'MAIN-ENHANCED-THREE-QUARTER-CANDIDATE.png', *(f'PT{i:02}.png' for i in range(1, 9)))


def load_catalog(path):
    raw = Path(path).read_bytes()
    catalog = json.loads(raw)
    if catalog.get('schemaVersion') != 1 or set(catalog.get('categories', {})) != set(CATEGORIES):
        raise ValueError('Expected the current Business/Gaming reference catalog')
    seen = set()
    for item in catalog['entries']:
        entry_id = item['id']
        if not entry_id or entry_id in seen or item['designCategory'] not in CATEGORIES:
            raise ValueError(f'Invalid or duplicate reference: {entry_id}')
        if not item['targetSlots'] or not set(item['targetSlots']) <= set(SLOTS):
            raise ValueError(f'Invalid image slot for {entry_id}')
        if any(not item.get(field) for field in ('imageUrl', 'sourcePage', 'reuse', 'storedSha256')):
            raise ValueError(f'Incomplete source or design notes for {entry_id}')
        seen.add(entry_id)
    return raw, catalog


def find_references(catalog, category, slot):
    return [row for row in catalog['entries']
            if row['designCategory'] == category and slot in row['targetSlots']]


def check_sync(paths):
    copies = {role: load_catalog(path) for role, path in paths.items()}
    original, catalog = copies['Drive']
    for role, (raw, _) in copies.items():
        if raw != original:
            raise ValueError(f'{role} catalog bytes differ from the Drive catalog')
    return {'state': 'REFERENCE_CATALOG_SYNC_VERIFIED', 'sha256': hashlib.sha256(original).hexdigest(),
            'counts': {category: sum(row['designCategory'] == category for row in catalog['entries'])
                       for category in CATEGORIES}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    lookup = sub.add_parser('lookup')
    lookup.add_argument('--catalog', type=Path, default=DEFAULT_CATALOG)
    lookup.add_argument('--category', choices=CATEGORIES, required=True)
    lookup.add_argument('--slot', choices=SLOTS, required=True)
    sync = sub.add_parser('sync-check')
    for flag in ('drive-copy', 'custom-copy', 'brand-copy'):
        sync.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'lookup':
            _, catalog = load_catalog(args.catalog)
            result = find_references(catalog, args.category, args.slot)
        else:
            result = check_sync({'Drive': args.drive_copy, 'Customization GitHub': args.custom_copy,
                                 'Brand GitHub': args.brand_copy})
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(1, str(error) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
