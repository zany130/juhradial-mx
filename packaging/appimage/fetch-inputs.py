#!/usr/bin/env python3
"""Fetch only checksummed build inputs; changed upstream assets fail closed."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request


def fetch(manifest, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for name, item in json.loads(manifest.read_text()).items():
        if Path(name).name != name or not item['url'].startswith('https://'):
            raise ValueError('Invalid build input')
        target = destination / name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == item['sha256']:
            continue
        with urllib.request.urlopen(item['url'], timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Checksum mismatch: ' + name)
        target.write_bytes(data)


if __name__ == '__main__':
    fetch(Path(sys.argv[1]), Path(sys.argv[2]))
