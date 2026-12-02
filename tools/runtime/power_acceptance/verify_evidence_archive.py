#!/usr/bin/env python3
"""Verify a framed phone evidence receipt and extract regular payload files only."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path, PurePosixPath


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--boot-id', required=True)
    args = parser.parse_args()
    receipt = json.loads(Path(str(args.archive) + '.receipt.json').read_text(encoding='utf-8-sig'))
    require(receipt['status'] == 'DEVICE_HOST_BYTES_SHA256_BOOT_MATCH', 'receipt status')
    require(receipt['boot_id'] == args.boot_id, 'receipt boot mismatch')
    require(0 < args.archive.stat().st_size <= 32 * 1024 * 1024, 'compressed size limit')
    require(args.archive.stat().st_size == receipt['bytes'], 'receipt bytes mismatch')
    require(hashlib.sha256(args.archive.read_bytes()).hexdigest() == receipt['sha256'], 'receipt SHA mismatch')
    require(not args.output.exists() and not args.output.is_symlink(), 'output must be new')
    with tarfile.open(args.archive, 'r:gz') as archive:
        members = archive.getmembers()
        require(len(members) <= 4096, 'member count limit')
        require(sum(member.size for member in members) <= 128 * 1024 * 1024, 'expanded size limit')
        seen = set()
        for member in members:
            path = PurePosixPath(member.name)
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in member.name, 'unsafe path')
            require(path.parts and path.parts[0] == 'payload', 'unexpected prefix')
            require(member.isdir() or member.isfile(), 'links/special files forbidden')
            require(str(path) not in seen, 'duplicate member')
            seen.add(str(path))
        args.output.mkdir(mode=0o700, parents=True)
        for member in members:
            destination = args.output.joinpath(*PurePosixPath(member.name).parts)
            if member.isdir():
                destination.mkdir(mode=0o700, parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with archive.extractfile(member) as source, destination.open('xb') as target:
                    while chunk := source.read(1024 * 1024):
                        target.write(chunk)
                destination.chmod(0o600)
    require((args.output / 'payload/boot-id').read_text().strip() == args.boot_id, 'payload boot mismatch')
    print(json.dumps({'status': 'EVIDENCE_RECEIPT_AND_SAFE_EXTRACTION_PASS',
                      'boot_id': args.boot_id, 'members': len(members),
                      'sha256': receipt['sha256']}))


if __name__ == '__main__':
    main()
