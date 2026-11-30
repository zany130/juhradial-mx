#!/usr/bin/env python3
"""Update/check formula support hashes; bump its revision when changing payloads."""
import argparse
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
FILES = ('packaging/native_input.py', 'packaging/homebrew/daemon-session.py',
         'packaging/homebrew/desktop.py', 'packaging/homebrew/overlay.sh',
         'packaging/homebrew/settings.sh', 'packaging/homebrew/check-runtime.py')


def update(check=False):
    path = ROOT / 'Formula/juhradial-mx.rb'
    source = path.read_text()
    width = max(map(len, FILES))
    block = '  SUPPORT_SHA256 = {\n' + ''.join(
        f'    "{name}"' + ' ' * (width - len(name) + 1)
        + f'=> "{hashlib.sha256((ROOT / name).read_bytes()).hexdigest()}",\n'
        for name in FILES) + '  }.freeze\n'
    if '  SUPPORT_SHA256 = {' in source:
        updated = re.sub(r'  SUPPORT_SHA256 = \{\n.*?  \}.freeze\n', lambda _: block, source, flags=re.S)
    else:
        updated = source.replace('  def install\n', block + '\n  def install\n', 1)
    if check:
        if updated != source:
            raise SystemExit('Support hashes changed; regenerate and bump the formula revision')
    else:
        path.write_text(updated)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    update(parser.parse_args().check)
