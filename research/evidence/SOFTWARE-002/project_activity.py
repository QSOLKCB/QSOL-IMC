# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Extract selected historical fields from saved DataCite Activities JSON. No network."""
import hashlib
import json
from pathlib import Path
import sys


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def project(history, doi):
    events = sorted(history['data'], key=lambda e: e['attributes']['version'])
    check(history['meta']['total'] == len(events) and history['meta']['totalPages'] == 1
          and len({e['id'] for e in events}) == len(events), 'incomplete history')
    state, summary, versions = {}, [], set()
    for seq, event in enumerate(events, 1):
        a = event['attributes']
        check(event['type'] == 'activities' and a['version'] == seq and
              a['prov:wasDerivedFrom'].lower() == 'https://doi.org/' + doi and
              a['prov:wasAttributedTo'] == 'https://api.datacite.org/repositories/cern.zenodo'
              and a['action'] == ('create' if seq == 1 else 'update'), 'unexpected activity')
        for name, change in a['changes'].items():
            if seq == 1:
                state[name] = change
            else:
                before, after = change
                check(state.get(name) == before, 'inconsistent history for ' + name)
                state[name] = after
        check(state['doi'].lower() == doi, 'wrong DOI')
        family = sorted(r['relatedIdentifier'].lower() for r in state['related_identifiers']
                        if r['relationType'] == 'HasVersion')
        versions.update(family)
        summary.append(dict(id=event['id'], time=a['prov:generatedAtTime'], revision=seq,
                            action=a['action'], fields=sorted(a['changes']) if seq > 1 else ['create'],
                            state=state['aasm_state'], version=state['version_info'], has_version=family))
    date, = [d['date'] for d in state['dates'] if d['dateType'] == 'Issued']
    return dict(doi=doi, activities='https://api.datacite.org/dois/' + doi + '/activities',
                events_sha256=digest(history['data']), history=summary,
                title=state['titles'][0]['title'], type=state['types']['resourceTypeGeneral'],
                issued=date, version=state['version_info'], creators=state['creators'],
                contributors=state['contributors'], rights=state['rights_list'],
                relations=state['related_identifiers'], historical_versions=sorted(versions))


if __name__ == '__main__':
    expected = json.loads(Path(__file__).with_name('registry.json').read_bytes())['observations']
    for item in expected:
        doi = item['doi']
        raw = Path(sys.argv[1]) / ('activity-' + doi.split('.')[-1] + '.json')
        check(project(json.loads(raw.read_bytes()), doi) == item['datacite'], 'changed ' + doi)
    print(f'{len(expected)} historical activity projections matched')
