# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Admit only pinned accession metadata and separately reviewed downloads. No evidence-directory discovery."""
from datetime import date
from hashlib import sha256
import json
import re
from urllib.parse import urlsplit

from full_text import CATALOGUE, digest, require, source_bytes, zip_members
from institute import RELEASE_DOI
from legacy import MANIFEST

ROOT = 'research/accessions/'
INDEX = ROOT + 'manifest.json'
REVIEWS = ROOT + 'reviews.json'
SCHEMA = ROOT + 'schema.json'
SCOPE = 'ARCHIVE-008 Pages metadata only'


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), 'duplicate JSON key')
    return result


def fingerprint(record):
    raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return sha256(raw.encode('utf-8')).hexdigest()


def validate_shape(data, schema):
    """Interpret the small closed subset used by the pinned JSON Schema."""
    def check(value, rule, path):
        if '$ref' in rule:
            return check(value, schema['$defs'][rule['$ref'].split('/')[-1]], path)
        if 'anyOf' in rule:
            for branch in rule['anyOf']:
                try:
                    check(value, branch, path)
                    return
                except ValueError:
                    continue
            raise ValueError('invalid value at ' + path)
        if 'enum' in rule:
            require(any(type(v) is type(value) and value == v for v in rule['enum']), 'unsupported ' + path)
            return
        kind = rule['type']
        expected = {'object': dict, 'string': str, 'null': type(None), 'array': list, 'integer': int}
        require(type(value) is expected[kind], 'wrong type at ' + path)
        if kind == 'object':
            require(value.keys() == set(rule['required']) == rule['properties'].keys(), 'fields at ' + path)
            for key, child in rule['properties'].items():
                check(value[key], child, path + '.' + key)
        elif kind == 'array':
            require(len(value) >= rule['minItems'], 'missing entries at ' + path)
            require(len({fingerprint(v) for v in value}) == len(value), 'duplicate at ' + path)
            for i, v in enumerate(value):
                check(v, rule['items'], f'{path}[{i}]')
        elif kind == 'integer':
            require(value >= rule['minimum'], 'invalid ' + path)
        elif kind == 'string':
            require(value.strip() == value and re.fullmatch(rule['pattern'], value)
                    and len(value) >= rule.get('minLength', 1), 'invalid ' + path)
    check(data, schema, 'accessions')


def check_review(row, receipt, policy):
    scope = 'Pages metadata and exact download' if download(row) else SCOPE
    require(isinstance(receipt, dict) and receipt.keys() == {
        'schema', 'policy_version', 'scope', 'record_id', 'record_sha256', 'checks'}
        and receipt['schema'] == 'qsol.academic-review.v1' and receipt['policy_version'] == policy['version']
        and receipt['scope'] == scope and receipt['record_id'] == row['id']
        and receipt['record_sha256'] == fingerprint(row), 'missing, stale or out-of-scope review')
    checks = receipt['checks']
    require(isinstance(checks, list) and len(checks) == len(policy['checks']), 'review checklist differs')
    for rule in policy['checks']:
        hits = [item for item in checks if isinstance(item, dict) and item.get('id') == rule['id']]
        require(len(hits) == 1 and hits[0].keys() == {'id', 'state', 'evidence'}, 'review check differs')
        item = hits[0]
        require(isinstance(item['evidence'], str) and item['evidence'].strip()
                and (item['state'] == 'pass' or rule['allow_not_applicable'] and item['state'] == 'not-applicable'),
                'incomplete review of ' + rule['id'])


def check_url(url):
    # Reject alternate encodings, credentials, redirects via query strings and DOI aliases.
    parts = urlsplit(url)
    require(re.fullmatch(r'https://[a-z0-9.-]+/[A-Za-z0-9._~/-]*', url)
            and re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}', parts.netloc)
            and parts.netloc not in {'doi.org', 'dx.doi.org', 'www.doi.org'}
            and '//' not in parts.path and not {'.', '..'}.intersection(parts.path.split('/')),
            'unsafe or ambiguous HTTPS URL')


def check_doi(doi):
    require(all(part and part not in {'.', '..'} for part in doi.split('/')), 'unsafe DOI path')


def download(row):
    asset = row['local_artifacts']
    return asset if isinstance(asset, dict) else None


def download_path(row):
    return ROOT + row['id'].lower() + '/files/' + download(row)['filename']


def add_downloads(root, files, pins):
    # Metadata approval alone never authorizes a binary file.
    selected = {r['id']: r for r in records(files) if download(r)}
    require(isinstance(pins, dict) and pins.keys() == selected.keys(), 'download roster differs')
    for key, row in selected.items():
        asset = download(row)
        path = download_path(row)
        require(path not in files and pins[key] == asset['sha256'], 'unexpected accession download')
        data = source_bytes(root, path, pins[key], asset['bytes'], prefix=('research', 'accessions'))
        if asset['media_type'] == 'application/pdf':
            require(data.startswith(b'%PDF-'), 'invalid preprint header')
        else:
            zip_members(data, None)  # Inspect paths, expansion bounds and CRCs without extracting.
        files[path] = data


def checked_downloads(files):
    paths = set()
    for row in records(files):
        asset = download(row)
        if asset:
            path = download_path(row)
            require(path in files and len(files[path]) == asset['bytes']
                    and digest(files[path]) == asset['sha256'], 'accession download differs')
            paths.add(path)
    return paths


def validate_record(row):
    asset = download(row)
    require((row['visibility'] == 'metadata and download') == bool(asset), 'download visibility mismatch')
    if asset:
        allowed = {'Preprint': ('application/pdf', 'pdf'), 'Software': ('application/zip', 'zip')}
        require(allowed.get(row['classification']) == (asset['media_type'], asset['filename'].rsplit('.', 1)[-1])
                and row['licence'] == 'CC BY 4.0' and row['authors'] and row['publication_date']
                and row['doi'], 'invalid accession download metadata')
    require(len(row['id']) <= 80 and row['programme']['id'] not in {'unknown', 'pending-classification'},
            'invalid accession or programme')
    for field in ('publication_date', 'registration_date', 'accession_date'):
        if row[field]:
            date.fromisoformat(row[field])
    require(bool(row['doi']) == (row['doi_status'] == 'assigned'), 'DOI state mismatch')
    if row['doi']:
        check_doi(row['doi'])
    if row['classification'] == 'Institutional research protocol registration':
        require(row['registration_date'] and not row['publication_date'], 'use the registration date')
    else:
        require(not row['registration_date'], 'unexpected registration date')
    for person in row['authors'] or []:
        if person['orcid']:
            digits = person['orcid'].replace('-', '')
            total = 0
            for digit in digits[:-1]:
                total = (total + int(digit)) * 2
            require('0123456789X'[(12 - total % 11) % 11] == digits[-1], 'bad ORCID checksum')
    if row['external_full_text']:
        check_url(row['external_full_text'])
    for identifier in row['identifiers']:
        check_url(identifier)
    for source in row['sources']:
        require('..' not in source['repository'] and not source['repository'].endswith('.'), 'unsafe repository')
        for path in source['paths']:
            require(all(part and not part.startswith('.') for part in path.split('/')), 'unsafe source path')


def path_for(key):
    return ROOT + key.lower() + '/index.html'


def title(row):
    return row['title'] + (': ' + row['subtitle'] if row['subtitle'] else '')


def records(files):
    return json.loads(files[INDEX])['records'] if INDEX in files else []


def targets(files):
    """Resolve local edges against actual edition IDs, without borrowing their fields."""
    items = json.loads(files[CATALOGUE])['records']
    if MANIFEST in files:
        items += json.loads(files[MANIFEST])['manuscripts']
    result = {r['id']: ('research/publications/' + r['id'] + '/index.html', r.get('doi')) for r in items}
    result.update({r['id']: (path_for(r['id']), r['doi']) for r in records(files)})
    return result


def admit(inputs, approved, files):
    data = inputs[INDEX]
    validate_shape(data, inputs[SCHEMA])
    rows = sorted(data['records'], key=lambda r: r['id'])
    ids = [r['id'] for r in rows]
    require(len(ids) == len(set(ids)) and ids == sorted(approved), 'duplicate or unauthorized accession')
    reviews = inputs[REVIEWS]
    require(isinstance(reviews, dict) and reviews.keys() == {'schema', 'reviews'}
            and reviews['schema'] == 'qsol.accession-reviews.v1' and isinstance(reviews['reviews'], list)
            and len(reviews['reviews']) == len(rows), 'unexpected review roster')
    policy = json.loads(files['standards/policy.json'])
    local = targets(files)
    identifiers = {doi.casefold() for _, doi in local.values() if doi} | {RELEASE_DOI}
    programmes = {p['id']: p['title'] for p in json.loads(files['research/library/programmes.json'])['programmes']}
    for row in rows:
        key = row['id']
        validate_record(row)
        if (row['doi'] or '').casefold() == '10.17605/osf.io/q3xh8':
            require(row['classification'] == 'Institutional research protocol registration',
                    'institutional protocol cannot be reclassified')
        require(key not in local and path_for(key) not in files, 'identity collision')
        local[key] = path_for(key), row['doi']
        programme = row['programme']
        require(programmes.setdefault(programme['id'], programme['title']) == programme['title'],
                'conflicting programme')
        for value in [row['doi'], *row['identifiers']]:
            if value:
                normalized = value.casefold().rstrip('/')
                require(normalized not in identifiers, 'duplicate persistent identifier')
                identifiers.add(normalized)
        matches = [r for r in reviews['reviews'] if isinstance(r, dict) and r.get('record_id') == key]
        require(len(matches) == 1, 'missing or duplicate review')
        check_review(row, matches[0], policy)
    by_id = {r['id']: r for r in rows}
    for row in rows:
        seen = set()
        for link in row['relationships']:
            target, relation = link['target'], link['relation']
            require((relation, target) not in seen and target != row['id'], 'duplicate or self relation')
            seen.add((relation, target))
            if target.startswith('10.'):
                check_doi(target)
                require(re.fullmatch(inputs[SCHEMA]['$defs']['doi']['pattern'], target)
                        and target.casefold() not in identifiers, 'invalid or already catalogued target DOI')
            elif target not in local:
                check_url(target)
            if relation == 'research protocol':
                require(target in by_id and by_id[target]['classification'] == 'Institutional research protocol registration',
                        'invalid protocol target')
            if relation == 'preservation copy':
                require(target.startswith('https://'), 'invalid preservation location')
    return (json.dumps(dict(data, records=rows), ensure_ascii=False, indent=2) + '\n').encode()


def doi_scope(files):
    """Grant new DOI visibility only where the reviewed projection actually uses it."""
    rows = records(files)
    if not rows:
        return {}
    local = targets(files)
    dois = {r['doi'].casefold() for r in rows if r['doi']}
    dois.update(link['target'].casefold() for r in rows for link in r['relationships']
                if link['target'].startswith('10.'))
    scopes = {name: dois for name in (INDEX, 'research/catalogue.json', 'research/find/index.html')}
    for row in rows:
        ids = [row['doi'], *(local[link['target']][1] for link in row['relationships'] if link['target'] in local)]
        ids.extend(edge['target'] for edge in row['relationships'] if edge['target'].startswith('10.'))
        scopes[path_for(row['id'])] = {d.casefold() for d in ids if d}
    return scopes
