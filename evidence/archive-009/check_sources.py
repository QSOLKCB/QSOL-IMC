# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Cross-check the census, recorded tags and evidence paths against local clones."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / 'research/evidence/SOFTWARE-002'


def require(value, message):
    if not value:
        raise ValueError(message)


def check(directory):
    census = json.loads((REVIEW / 'census.json').read_bytes())
    rows = census['repositories']
    by_name = {row['name']: row for row in rows}
    by_doi = {row['doi'].lower(): row for row in census['identifiers']}
    require(len(rows) == len(by_name) == len({r['github_id'] for r in rows})
            == census['repository_count'] == 159, 'repository roster')
    require(len(by_doi) == len(census['identifiers']) == 140, 'identifier roster')
    require(sum(r['release_count'] for r in rows) == census['release_entries'] == 1296, 'release count')
    require(by_name['QSOL-IMC']['commit'] == census['base'], 'institution snapshot')
    require(all(set(r['references']) <= by_doi.keys() for r in rows), 'unknown DOI reference')
    projects = json.loads((ROOT / 'research/software/projects.json').read_bytes())['projects']
    require({p['name'] for p in projects} == {r['name'] for r in rows if r['evidence_status'] == 'curated'}
            == {'GALAXY', 'GLUBALL', 'NEXUS', 'OPT'}, 'project roster')

    def git(name, *args):
        require(name in by_name and re.fullmatch(r'[A-Za-z0-9_.-]+', name)
                and name not in ('.', '..'), 'repository name')
        repo = ROOT if name == 'QSOL-IMC' else directory / name
        return subprocess.check_output(
            ['git', '-C', str(repo), *args], text=True,
            env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_ALLOW_PROTOCOL': ''}).strip()

    def verify(name, rev):
        ref = 'refs/tags/' + rev['tag'] if 'tag' in rev else rev['commit']
        result = git(name, 'rev-parse', '--revs-only', '--end-of-options', ref + '^{commit}', ref + '^{tree}')
        require(result.splitlines() == [rev['commit'], rev['tree']], name + ' ' + ref)

    for row in rows:
        name = row['name']
        verify(name, row)
        paths = git(name, 'ls-tree', '--name-only', '-r', row['commit']).splitlines()
        require([p for p in paths if p.lower().endswith('citation.cff')] == row['citation_files'],
                name + ' citation paths')
    docs = set()
    for project in projects:
        name, development = project['name'], project['development']
        require(all(development[k] == by_name[name][k] for k in ('commit', 'tree')), name)
        verify(name, project['latest_release'])
        for doc in project['documents']:
            spec = development['commit'] + ':' + doc['path']
            require(git(name, 'rev-parse', '--verify', spec) == doc['blob'], spec)
            docs.add((name, doc['path']))

    observed = json.loads((REVIEW / 'registry.json').read_bytes())['observations']
    require(len(observed) == len({r['doi'] for r in observed}) == 12, 'family roster')
    tags = set()
    for obs in observed:
        item = by_doi[obs['doi']]
        require((item['existing_id'] or item['proposed_id']) == obs['id']
                and item['role'] == obs['role'], obs['doi'])
        name = obs['project']
        for release in obs.get('source_releases', []):
            verify(name, release)
            tags.add((name, release['tag']))
        if 'proof_supplement' in obs:
            proof = obs['proof_supplement']
            verify(name, proof)
            require(git(name, 'cat-file', '-t', proof['commit'] + ':' + proof['path']) == 'blob',
                    'supplement path')
    proposals = {item['proposed_id']: doi for doi, item in by_doi.items() if item['proposed_id']}
    records = json.loads((ROOT / 'research/accessions/manifest.json').read_bytes())['records']
    require(proposals == {r['id']: r['doi'] for r in records if r['classification'] == 'Software'}
            and len(proposals) == 5 and len(tags) == 9, 'software admissions')
    return dict(result='PASS', census_trees=len(rows), citation_paths=sum(len(r['citation_files']) for r in rows),
                repositories=Counter(r['evidence_status'] for r in rows), identifiers=len(by_doi),
                release_tags=len(tags), development_documents=len(docs), proposals=proposals)


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
