#!/usr/bin/env python3
"""Check a Google Sheets answer (argument 1) before it replaces the published file (argument 2).

Fails when the answer has no rows (an error, an expired key) or fewer than half of the published ones.
"""
import json
import sys
from pathlib import Path


def count(path):
    """Return the number of rows in a raw answer or in a file made by fix_json.py."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return len(data if isinstance(data, list) else data.get('values', []))


def main():
    """Return 0 when the answer can be published."""
    answer, published = sys.argv[1:3]
    try:
        rows = count(answer)
    except ValueError as exc:
        print(f'::error::{published}: the answer is not JSON: {exc}')
        return 1
    try:
        before = count(published)
    except (OSError, ValueError):
        before = 0
    if rows < 2 or rows < before / 2:
        print(f'::error::{published}: {rows} rows, the published file has {before}; it was not replaced')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
