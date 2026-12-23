#!/usr/bin/env python3
"""Build data/v2/systems.json (datoso 2.x) from the Systems tab, columns A to F.

Column F ("Override v2") replaces the Override cell for datoso 2.x when it has a value; datoso 1.x reads
data/systems.json, which only has columns A to E. The output is a plain list of rows with the JSON cells parsed.
The sheet is checked first: on any error nothing is written, so the last good file stays online.
"""
import json
import sys
from pathlib import Path

COLUMNS = {'Company': 'company', 'Name': 'system', 'Override': 'override', 'Configs': 'extra_configs',
           'SystemType': 'system_type'}
OVERRIDE_V2 = 'Override v2'
JSON_FIELDS = ('override', 'extra_configs')
MIN_ROWS = 300  # fewer means a partial or empty answer from the API


def cell(row, headers, name):
    """Return a cell's text ('' when the row is shorter or the column does not exist)."""
    index = headers.index(name) if name in headers else len(row)
    return row[index].strip() if index < len(row) else ''


def build(data):
    """Return (rows, errors) for the raw answer of the Google Sheets API."""
    values = data.get('values')
    if not values:
        return [], [f'no rows in the answer: {json.dumps(data)[:200]}']
    headers = [header.strip() for header in values[0]]
    missing = [name for name in COLUMNS if name not in headers]
    if missing:
        return [], [f'missing columns: {", ".join(missing)}']
    rows, errors = [], []
    for number, raw in enumerate(values[1:], start=2):
        if not any(value.strip() for value in raw):
            continue
        row = {'company': None}
        for name, field in COLUMNS.items():
            text = cell(raw, headers, name)
            if field == 'override':
                text = cell(raw, headers, OVERRIDE_V2) or text
            if not text:
                continue
            if field in JSON_FIELDS:
                try:
                    text = json.loads(text)
                except json.JSONDecodeError as exc:
                    errors.append(f'row {number} ({cell(raw, headers, "Name")}): {field} is not valid JSON: {exc}')
                    continue
            row[field] = text
        rows.append(row)
    if len(rows) < MIN_ROWS:
        errors.append(f'only {len(rows)} rows, expected at least {MIN_ROWS}')
    return rows, errors


def main():
    """Read the raw answer (argument 1) and write the v2 file (argument 2)."""
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        rows, errors = build(json.loads(source.read_text(encoding='utf-8')))
    except json.JSONDecodeError as exc:
        rows, errors = [], [f'the answer is not JSON: {exc}']
    if errors:
        for error in errors:
            print(f'::error::systems v2: {error}')
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{target}: {len(rows)} rows')
    return 0


if __name__ == '__main__':
    sys.exit(main())
