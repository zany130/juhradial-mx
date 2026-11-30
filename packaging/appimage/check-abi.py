#!/usr/bin/env python3
"""Gate all bundled ELF files against the declared glibc symbol baseline."""
import argparse
from pathlib import Path
import re
import subprocess


def check(root, maximum):
    limit = tuple(map(int, maximum.split('.')))
    failures, count = [], 0
    for path in sorted(root.rglob('*')):
        if not path.is_file() or path.is_symlink():
            continue
        with path.open('rb') as stream:
            if stream.read(4) != b'\x7fELF':
                continue
        count += 1
        symbols = subprocess.check_output(['readelf', '--version-info', str(path)], text=True)
        versions = {tuple(map(int, value.split('.'))) for value in re.findall(r'GLIBC_(\d+(?:\.\d+)+)', symbols)}
        if any(value > limit for value in versions):
            failures.append(str(path) + ': GLIBC_' + '.'.join(map(str, max(versions))))
    if not count:
        raise RuntimeError('No ELF files found; ABI check cannot pass an empty payload')
    if failures:
        raise RuntimeError('glibc baseline exceeded:\n' + '\n'.join(failures))
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--max-glibc', default='2.36')
    args = parser.parse_args()
    print('Checked', check(args.root, args.max_glibc), 'ELF files; maximum GLIBC', args.max_glibc)
