"""Host-only documentation inventory; no device, network or secret log access.

Usage: python tools/document_inventory.py --root PROJECT --output NEW_JSON
Only project docs/ and artifact Markdown are indexed; source vendor docs excluded.
This inventories coverage candidates, not proof of semantic review or runtime PASS.
"""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    rows = []
    for base in ('docs', 'artifacts'):
        folder = root / base
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob('*.md')):
            resolved = path.resolve(strict=True)
            resolved.relative_to(root)  # refuse escaped symlinks
            data = path.read_bytes()
            rows.append({'path': path.relative_to(root).as_posix(), 'bytes': len(data),
                         'sha256': hashlib.sha256(data).hexdigest()})
    payload = {'schema_version': 1, 'scope': 'project Markdown paths and bytes only; not semantic or artifact verification',
               'counts': {base: sum(x['path'].startswith(base + '/') for x in rows) for base in ('docs', 'artifacts')},
               'files': rows}
    # Create-only: a new run must name a new snapshot rather than overwrite history.
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(payload['counts']))


if __name__ == '__main__':
    main()
