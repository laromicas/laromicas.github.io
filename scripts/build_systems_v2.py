#!/usr/bin/env python3
"""Build data/v2/systems.json (datoso 2.x) from the SystemsV2 tab.

A row with an empty "Alias system" is a system: its folders and its settings. Any other row is an alias: a name
found in DATs ("Alias company", "Alias system") that goes to the system in "Company" and "System" and takes its
settings, except those the alias sets itself. "Fixed type" (yes): Type also wins over a type in the DAT's own name.
Tag cells have "tag = value", several separated by ";".
The sheet is checked first: on any error nothing is written, so the last good file stays online.
"""
import json
import re
import sys
from pathlib import Path

COLUMNS = ('Company', 'System', 'Alias company', 'Alias system', 'Collection', 'Suffix', 'Type', 'Fixed type',
           'Tag type', 'Tag suffix')
DEFAULT_SUFFIX = re.compile(r'Default suffix \((\w+)\)')  # one column per seed
MIN_ROWS = 300  # fewer means a partial or empty answer from the API


def tag_rules(text, errors, where):
    """Return {tag: value} from a tag cell."""
    rules = {}
    for rule in filter(None, map(str.strip, re.split(r'[;\n]', text))):
        tag, equals, value = (part.strip() for part in rule.partition('='))
        if not (tag and equals and value):
            errors.append(f'{where}: "{rule}" is not "tag = value"')
            continue
        rules[tag] = value
    return rules


def read_rows(values, errors):
    """Return the sheet's rows as dicts, with the settings parsed."""
    headers = [header.strip() for header in values[0]]
    if missing := [name for name in COLUMNS if name not in headers]:
        errors.append(f'missing columns: {", ".join(missing)}')
        return []
    rows = []
    for number, raw in enumerate(values[1:], start=2):
        cells = dict.fromkeys(headers, '') | {header: text.strip() for header, text in zip(headers, raw)}
        if not any(cells.values()):
            continue
        where = f'row {number} ({cells["Alias system"] or cells["System"]})'
        if not cells['System']:
            errors.append(f'{where}: System is empty')
        rows.append({
            'where': where, 'target': (cells['Company'] or None, cells['System']),
            'dat': (cells['Alias company'] or None, cells['Alias system']) if cells['Alias system'] else None,
            'collection': cells['Collection'], 'suffix': cells['Suffix'], 'type': cells['Type'],
            'fixed': cells['Fixed type'].lower() == 'yes',
            'empty_suffix': {match[1]: cells[header] for header in headers
                             if (match := DEFAULT_SUFFIX.fullmatch(header)) and cells[header]},
            'tag_type': tag_rules(cells['Tag type'], errors, where),
            'tag_suffix': tag_rules(cells['Tag suffix'], errors, where),
        })
        if cells['Fixed type'].lower() not in ('', 'yes'):
            errors.append(f'{where}: Fixed type is "yes" or empty')
        if not cells['Alias system'] and (cells['Alias company'] or cells['Collection'] or cells['Suffix']):
            errors.append(f'{where}: Alias company, Collection and Suffix are only for aliases (fill Alias system)')
    return rows


def output_row(row, system):
    """Return the row datoso reads; an alias starts from its system's settings."""
    company, name = row['dat'] or row['target']
    out = {'company': company, 'system': name, 'system_type': row['type'] or system['type']}
    override = {'modifier': out['system_type'] if row['fixed'] or system['fixed'] else None}
    if row['dat']:
        override |= {'company': row['target'][0], 'system': row['target'][1], 'collection': row['collection'],
                     'suffix': row['suffix']}
    override = {key: value for key, value in override.items() if value}
    if company and not row['target'][0]:
        override['company'] = ''  # the DAT names a company, the system has none
    if override:
        out['override'] = override
    merged = {key: system[key] | row[key] for key in ('empty_suffix', 'tag_type', 'tag_suffix')}
    if_suffix = {}
    for key, name in (('tag_suffix', 'suffix'), ('tag_type', 'modifier')):
        for tag, value in merged[key].items():
            if_suffix.setdefault(tag, {})[name] = value
    extra = {'empty_suffix': merged['empty_suffix'], 'if_suffix': if_suffix}
    if extra := {key: value for key, value in extra.items() if value}:
        out['extra_configs'] = extra
    return out


def build(data):
    """Return (rows, errors) for the raw answer of the Google Sheets API."""
    if not data.get('values'):
        return [], [f'no rows in the answer: {json.dumps(data)[:200]}']
    errors, seen, output = [], set(), []
    rows = read_rows(data['values'], errors)
    systems = {row['target']: row for row in rows if not row['dat']}
    for row in rows:
        found = row['dat'] or row['target']
        if found in seen:
            errors.append(f'{row["where"]}: {found} is there twice')
        seen.add(found)
        system = systems.get(row['target'])
        if not system:
            errors.append(f'{row["where"]}: there is no row for the system {row["target"]}')
        elif not system['type']:
            errors.append(f'{row["where"]}: Type is empty')
        else:
            output.append(output_row(row, system))
    if not errors and len(output) < MIN_ROWS:
        errors.append(f'only {len(output)} rows, expected at least {MIN_ROWS}')
    return output, errors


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
