# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Join explicitly selected software projects to already admitted identities."""
from html import escape
import json
from pathlib import Path
import posixpath
import re

import accessions
from accession_reader import anchor, page
from full_text import CATALOGUE, require

ROOT = 'research/software/'
INDEX = ROOT + 'index.html'
PROJECTS = ROOT + 'projects.json'
REGISTRY = 'research/evidence/SOFTWARE-002/registry.json'
EDITIONS = 'research/evidence/SOFTWARE-006/registry.json'
SNAPSHOTS = 'research/evidence/SOFTWARE-008/snapshots.json'
CONTRIBUTIONS = 'research/evidence/SOFTWARE-010/contributions.json'
MERGES = 'research/evidence/SOFTWARE-012/contributions.json'
RELEASE_BATCHES = ('research/evidence/SOFTWARE-004/releases.json',
                   'research/evidence/SOFTWARE-005/releases.json',
                   'research/evidence/SOFTWARE-006/releases.json',
                   'research/evidence/SOFTWARE-007/releases.json',
                   'research/evidence/SOFTWARE-009/releases.json',
                   'research/evidence/SOFTWARE-011/releases.json',
                   'research/evidence/SOFTWARE-013/releases.json',
                   'research/evidence/SOFTWARE-014/releases.json')
HERE = Path(__file__).parent


def check_revision(revision):
    for key in ('commit', 'tree'):
        require(re.fullmatch('[a-f0-9]{40}', revision[key]), 'invalid source revision')
    if 'tag' in revision:
        require(re.fullmatch(r'v\d+\.\d+\.\d+', revision['tag']), 'invalid tag')


def release_resources(release, row, name):
    """Expose only reviewed Pages and tag-specific download links, never local files."""
    references = [e for e in row['relationships'] if e['relation'] == 'references']
    prefix = f'https://github.com/{release["repository"]}/releases/download/{release["tag"]}/'
    if 'demo' not in release and 'assets' not in release:
        require(not any(e['target'].startswith(prefix) for e in references), 'missing release assets')
        return {}
    require(isinstance(release.get('assets'), list), 'missing release assets')
    expected = {}
    if 'demo' in release:
        demo = release['demo']
        require(demo == f'https://qsolkcb.github.io/{name}/', 'unexpected demo')
        expected[demo] = 'metadata checked'
        for link in references:
            if link['target'].startswith(demo):
                expected[link['target']] = 'metadata checked'
    else:
        require(release['assets'], 'empty release without a demo')
    for asset in release['assets']:
        require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', asset['name'])
                and asset['url'] == prefix + asset['name'] and asset['url'] not in expected
                and re.fullmatch(r'[a-f0-9]{64}', asset['sha256']) and asset['bytes'] > 0,
                'invalid release asset')
        expected[asset['url']] = 'bytes checked'
    require(len(references) == len(expected)
            and {e['target']: e['verification'] for e in references} == expected,
            'release links differ from accession')
    return dict(resources=[dict(url=e['target'], label=e['label']) for e in references],
                assets=release['assets'])


def snapshot_resources(source, row, name):
    """A Git revision identifies the code without implying a release or publication date."""
    require(not {'tag', 'published_at', 'release_url', 'version', 'assets'} & source.keys()
            and row['publication_date'] is None and row['registration_date'] is None
            and row['version'] == 'Git ' + source['commit'][:12], 'unexpected snapshot edition')
    blob = f'https://github.com/{source["repository"]}/blob/{source["commit"]}/'
    demo = f'https://qsolkcb.github.io/{name}/'
    references = [e for e in row['relationships'] if e['relation'] == 'references']
    expected = {demo: 'metadata checked', blob + 'docs/RESULTS.md': 'source pinned',
                blob + 'docs/SOURCES.md': 'source pinned'}
    require(source['demo'] == demo and len(references) == len(expected)
            and {e['target']: e['verification'] for e in references} == expected
            and {'docs/RESULTS.md', 'docs/SOURCES.md'} <= source['file_sha256'].keys(),
            'unexpected snapshot resources')
    return dict(resources=[dict(url=e['target'], label=e['label']) for e in references])


def source_profiles(evidence, admitted, names, *, snapshots=False):
    """Bind source editions to reviewed accessions without creating DOI families."""
    kind = 'snapshots' if snapshots else 'releases'
    require(evidence['schema'] == f'qsol.software.{kind}.v1', 'unexpected source evidence')
    profiles = []
    for source in sorted(evidence[kind], key=lambda r: r['id']):
        key, repo = source['id'], source['repository']
        row = admitted.get(key)
        check_revision(source)
        name = repo.removeprefix('QSOLKCB/')
        require(re.fullmatch(r'[a-zA-Z0-9_-]+', name) and name.lower() not in names
                and repo == 'QSOLKCB/' + name, 'invalid or duplicate source project')

        require(row and row['classification'] == 'Software' and row['verification'] == 'source pinned'
                and row['doi'] == source.get('doi') and (not snapshots or 'doi' not in source)
                and row['doi_status'] == ('assigned' if row['doi'] else 'unknown')
                and not accessions.download(row)
                and row['title'] == source['title'] and row['licence'] == source['licence']
                and [p['name'] for p in row['authors'] or []] == [source['author']]
                and row['contributors'] == source.get('contributors', []),
                'source metadata differs from accession')
        supplements = [dict(role='evidence', **source[field])
                       for field in ('credit_source', 'development_source') if field in source]
        require([s for s in row['sources'] if s['role'] == 'evidence'] == supplements,
                'supplementary source differs from accession')
        implementation = [s for s in row['sources'] if s['role'] == 'software implementation']
        links = [e['target'] for e in row['relationships'] if e['relation'] == 'software implementation']
        require(len(implementation) == 1 and implementation[0]['repository'] == repo
                and implementation[0]['commit'] == source['commit']
                and set(implementation[0]['paths']) == source['file_sha256'].keys(),
                'source revision differs from accession')
        tree = f'https://github.com/{repo}/tree/{source["commit"]}'
        require(row['external_full_text'] in (None, tree), 'unexpected external source link')
        if snapshots:
            require(links == [tree] and row['external_full_text'] == tree, 'snapshot link mismatch')
            edition = snapshot_resources(source, row, name)
        else:
            require(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', source['published_at'])
                    and row['publication_date'] == source['published_at'][:10]
                    and row['version'] == source['version'] and source['tag'] == 'v' + row['version']
                    and links == [source['release_url']]
                    and links[0] == f'https://github.com/{repo}/releases/tag/{source["tag"]}',
                    'source release or tag differs from accession')
            edition = dict(tag=source['tag'], issued=row['publication_date'], published_at=source['published_at'],
                           **release_resources(source, row, name))
            if row['doi']:
                edition['doi'] = row['doi']
        profiles.append(dict(id=key, name=name, path=accessions.path_for(key), repository=repo,
                             commit=source['commit'], **edition,
                             discipline=row['discipline'], summary=row['summary'], licence=row['licence'],
                             author=source['author'], contributors=row['contributors'],
                             verification=row['evidence'][0]))
    return profiles


def source_groups(sources):
    """Keep every accession independently citable behind a stable project anchor."""
    groups = {}
    # Multiple editions can ship on the same UTC date. Snapshots have no publication time.
    for source in sorted(sources, key=lambda r: r.get('published_at', ''), reverse=True):
        groups.setdefault(source['name'].lower(), []).append(source)
    return groups


def byline(person):
    orcids = [i['nameIdentifier'] for i in person['nameIdentifiers']
              if i['nameIdentifierScheme'] == 'ORCID']
    require(len(orcids) <= 1, 'ambiguous creator identity')
    return person['name'], orcids[0] if orcids else None


def contribution_profile(data, admitted):
    """Keep the external release separate from institute projects and release bylines."""
    row = admitted.get(data['id'])
    repo = data['repository']
    pulls = sorted(data['pulls'], key=lambda p: p['number'])
    require(data['schema'] == 'qsol.software.contributions.v1'
            and repo == 'jbruchon/yt-dlp-enhanced' and data['submitted_by'] == 'EmergentMonk'
            and data['merged_by'] == 'jbruchon' and data['fork'] == 'QSOLKCB/yt-dlp-enhanced'
            and row and row['classification'] == 'Software' and row['verification'] == 'source pinned'
            and row['visibility'] == 'metadata only' and row['version'] == data['tag']
            and row['publication_date'] == data['published_at'][:10]
            and row['external_full_text'] == f"https://github.com/{repo}/tree/{data['commit']}",
            'invalid upstream contribution record')
    check_revision(dict(commit=data['commit'], tree=data['tree']))
    require([p['number'] for p in pulls] == [4, 6, 10, 11, 13, 14, 15, 16, 17, 18]
            and len({p['merge'] for p in pulls}) == len(pulls), 'unexpected release contributions')
    targets = [f"https://github.com/{repo}/releases/tag/{data['tag']}"]
    for p in pulls:
        check_revision(dict(commit=p['merge'], tree=p['tree']))
        require(p['merge'] in row['keywords'] and p['merged_at'] < data['published_at']
                and p['ahead_by'] > 0, 'unbound merge or date')
        targets.append(f"https://github.com/{repo}/pull/{p['number']}")
    require([e['target'] for e in row['relationships']] == targets, 'upstream links differ')
    return dict(data, name=repo.split('/')[1], pulls=pulls, path=accessions.path_for(row['id']),
                summary=row['summary'])


def merge_profile(data, release, admitted):
    """Cite master commits separately from the preceding tagged contribution set."""
    repo = release['repository']
    row = admitted.get(data['id'])
    pulls = sorted(data['pulls'], key=lambda p: p['number'])
    require(data['schema'] == 'qsol.software.merges.v1' and data['branch'] == 'master'
            and all(data[k] == release[k] for k in ('repository', 'fork', 'submitted_by', 'merged_by'))
            and data['previous'] == {k: release[k] for k in ('tag', 'commit')}
            and row and row['classification'] == 'Software' and row['verification'] == 'source pinned'
            and row['visibility'] == 'metadata only' and row['version'] == 'PRs 28 and 31'
            and [(p['number'], p['issue']) for p in pulls] == [(28, 27), (31, 29)],
            'invalid upstream merge record')
    first, last = pulls
    sources = [(s['repository'], s['commit']) for s in row['sources'] if s['role'] == 'source snapshot']
    base = f'https://github.com/{repo}'
    require(sources == [(repo, p['merge']) for p in pulls] and first['merge'] == last['parent']
            and row['external_full_text'] == base + '/tree/' + last['merge']
            and release['published_at'] < first['merged_at'] < last['merged_at']
            and 0 < first['ahead_of_tag'] < last['ahead_of_tag'], 'unbound upstream history')
    targets = []
    for p in pulls:
        check_revision(dict(commit=p['merge'], tree=p['tree']))
        require(p['merged_at'][:10] == row['publication_date'] and p['merge'] in row['keywords'],
                'unbound merge or date')
        targets.extend([f"{base}/pull/{p['number']}", f"{base}/actions/runs/{p['runs']['Core Tests']}"])
    require([r['target'] for r in row['relationships'][:len(targets)]] == targets, 'unbound CI or pull')
    return dict(data, name=release['name'], slug=release['name'] + '-' + row['publication_date'].replace('-', ''),
                pulls=pulls, path=accessions.path_for(row['id']), summary=row['summary'], commit=last['merge'])


def join(inputs, roster, files):
    selection, evidence = inputs[PROJECTS], inputs[REGISTRY]
    require(selection['schema'] == 'qsol.research.software.v1'
            and evidence['schema'] == 'qsol.software.registry.v1'
            and selection['observed_on'] == evidence['observed_on'], 'software source mismatch')
    projects = selection['projects']
    require(roster and len(roster) == len(set(roster))
            and sorted(p['name'] for p in projects) == sorted(roster),
            'unauthorized software selection')
    observations, dates = {}, {}
    for batch in (evidence, inputs[EDITIONS]):
        require(batch['schema'] == 'qsol.software.registry.v1', 'unexpected registry evidence')
        for obs in batch['observations']:
            key = obs['id']
            require(key not in observations, 'duplicate observation')
            observations[key] = obs
            dates[key] = batch['observed_on']
    local = accessions.targets(files)
    rows = {r['id']: r for r in json.loads(files[CATALOGUE])['records'] + accessions.records(files)}
    recovered = {r['id']: r['doi'] for r in inputs['research/records.json']['records']}
    used = set()

    def identity(key, project, role):
        obs = observations[key]
        record, data = rows[key], obs['datacite']
        doi = obs['doi']
        require(key not in used and obs['project'] == project and obs['role'] == role
                and local[key][1] == doi == data['doi'] and local[key][0] in files
                and record['title'] == data['title'] and record['version'] == data['version']
                and record['publication_date'] == data['issued']
                and record.get('classification', record.get('resource_type')) == data['type'] == 'Software',
                'software identity mismatch')
        used.add(key)
        prior = obs['recovery_id']
        if prior:
            require(recovered.get(prior) == doi and prior not in local and prior in record['keywords'],
                    'unbound recovery identity')
        return dict(id=key, doi=doi, title=record['title'], version=record['version'],
                    issued=record['publication_date'], path=local[key][0], recovery_id=prior)

    result = []
    for p in sorted(projects, key=lambda r: r['name']):
        name = p['name']
        require(re.fullmatch('[A-Z][A-Z0-9-]*', name) and p['repository'] == 'QSOLKCB/' + name
                and p['demo'] in (None, f'https://qsolkcb.github.io/{name}/'), 'invalid project link')
        check_revision(p['development'])
        check_revision(p['latest_release'])
        for doc in p['documents']:
            require(re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_./-]*', doc['path'])
                    and all(part and not part.startswith('.') for part in doc['path'].split('/'))
                    and re.fullmatch('[a-f0-9]{40}', doc['blob']), 'invalid document')
        if p['related']:
            require(p['related']['id'] in rows, 'unknown related work')
        observed = p.get('observed_on', selection['observed_on'])
        require(all(dates.get(k) == observed for k in [p['concept'], *p['versions']]),
                'software observation date mismatch')
        concept = identity(p['concept'], name, 'concept')
        family = observations[p['concept']]['datacite']['historical_versions']
        versions = []
        for key in p['versions']:
            v = identity(key, name, 'version')
            obs, row = observations[key], rows[key]
            data = obs['datacite']
            require(v['doi'] in family and [r['relatedIdentifier'] for r in data['relations']
                    if r['relationType'] == 'IsVersionOf'] == [concept['doi']], 'wrong version family')
            licence = 'mpl-2.0' if key == 'RSH-410' else 'cc-by-4.0'
            require(obs['zenodo']['status'] == 'removed' and obs['zenodo']['removed'] == '2026-12-01'
                    and data['rights'][0]['rightsIdentifier'] == licence,
                    'unreviewed availability or rights change')
            releases = obs['source_releases']
            require([r['tag'] for r in releases] == ['v' + s.removeprefix('v')
                    for s in v['version'].split('–')], 'version and release differ')
            for release in releases:
                check_revision(release)
            if 'sources' in row:
                expected_licence = 'MPL-2.0' if licence == 'mpl-2.0' else 'CC BY 4.0 (DataCite deposit statement)'
                require(row['licence'] == expected_licence, 'accession differs from deposit licence')
                require([e['target'] for e in row['relationships'] if e['relation'] == 'software implementation']
                        == ['https://github.com/' + p['repository'] + '/releases/tag/' + r['tag'] for r in releases],
                        'wrong release location')
                if 'proof_supplement' in obs:
                    proof = obs['proof_supplement']
                    check_revision(proof)
                    require(any(s['commit'] == proof['commit'] and proof['path'] in s['paths']
                                and s['role'] == 'computational verification supplement'
                                and s['repository'] == p['repository'] for s in row['sources']),
                            'unbound proof supplement')
                sources = [s for s in row['sources'] if s['role'] == 'software implementation']
                require([(s['repository'], s['commit']) for s in sources] ==
                        [(p['repository'], r['commit']) for r in releases], 'unbound source')
                require([e['target'] for e in row['relationships'] if e['relation'] == 'concept DOI']
                        == [concept['id']], 'wrong concept link')
                require([(a['name'], a['orcid']) for a in row['authors']] ==
                        [byline(a) for a in data['creators']]
                        and row['contributors'] == [{'name': c['name'], 'role': c['contributorType']}
                                                    for c in data['contributors']], 'wrong attribution')
            versions.append(dict(v, releases=releases, availability=obs['zenodo']['status'],
                                 removed=obs['zenodo']['removed']))
        require(versions and {v['doi'] for v in versions} == set(family), 'incomplete software family')
        result.append(dict(p, versions=versions, concept=concept, observed_on=observed))
    require(used == set(observations), 'unselected software identity')
    admitted = {r['id']: r for r in accessions.records(files)}
    names = {name.lower() for name in roster}
    releases = [r for batch in RELEASE_BATCHES for r in source_profiles(inputs[batch], admitted, names)]
    snapshots = source_profiles(inputs[SNAPSHOTS], admitted, names, snapshots=True)
    sources = releases + snapshots
    require(len({r['id'] for r in sources}) == len(sources), 'duplicate source accession')
    for group in source_groups(sources).values():
        require(len({r['name'] for r in group}) == 1
                and len({r.get('tag') for r in group}) == len(group), 'duplicate or ambiguous source edition')
        for current, previous in zip(group, group[1:]):
            require([e['target'] for e in admitted[current['id']]['relationships']
                     if e['relation'] == 'prior version'] == [previous['id']], 'missing edition history')
    release = contribution_profile(inputs[CONTRIBUTIONS], admitted)
    merges = merge_profile(inputs[MERGES], release, admitted)
    return dict(selection, projects=result, source_releases=releases, source_snapshots=snapshots,
                upstream_contributions=[release, merges],
                observed_on=max(dates.values()), snapshots_observed_on=inputs[SNAPSHOTS]['observed_on'],
                releases_observed_on=max(inputs[batch]['observed_on'] for batch in RELEASE_BATCHES))


def release_links(repo, release):
    tag, sha = release['tag'], release['commit']
    return (anchor(repo + '/releases/tag/' + tag, tag) + ' · ' +
            anchor(repo + '/tree/' + sha, sha[:10]))


def local_link(record, label):
    return anchor(posixpath.relpath(record['path'], ROOT), label)


def project_html(p, local):
    name, concept = p['name'], p['concept']
    repo = 'https://github.com/' + p['repository']
    sha = p['development']['commit']
    versions = []
    for v in p['versions']:
        bindings = ' &nbsp; '.join(release_links(repo, r) for r in v['releases'])
        title = v['title'].split(': ', 1)[-1]
        prior = ' · recovered from ' + escape(v['recovery_id']) if v['recovery_id'] else ''
        versions.append(f'''<li>
<div class="sw-date"><strong>{escape(v['version'])}</strong> <time>{v['issued']}</time></div>
<h4>{local_link(v, title)}</h4>
<p class="sw-id">{escape(v['id'])}{prior}</p>
<p>{anchor('https://doi.org/' + v['doi'], v['doi'])} · {local_link(v, 'Cite record')}</p>
<p class="sw-source">Source {bindings}</p></li>''')
    links = ''.join('<li>' + anchor(repo + '/blob/' + sha + '/' + d['path'], d['label']) + '</li>'
                    for d in p['documents'])
    related = p['related']
    if related:
        links += '<li>' + anchor(posixpath.relpath(local[related['id']][0], ROOT), related['label']) + '</li>'
    demo = anchor(p['demo'], 'Open live demo ↗') if p['demo'] else ''
    return f'''<article class="sw-project" id="{name.lower()}" tabindex="-1">
<header><div><p class="eyebrow">{escape(p['discipline'])} / {escape(p['programme'])}</p>
<h2>{name}</h2></div><nav>{anchor(repo, 'Repository ↗')}{demo}<a href="#collection">All projects ↑</a></nav></header>
<p class="sw-lede">{escape(p['description'])}</p>
<div class="sw-columns"><section><h3>Archived citations</h3>
<p class="sw-family">Concept DOI · {local_link(concept, concept['id'])}<br>
{anchor('https://doi.org/' + concept['doi'], concept['doi'])}</p>
<p class="sw-note">Registry checked {p['observed_on']}. Use the concept for the family and a version for a specific result.
Zenodo retains citations after removal on 1 December 2026. Local records contain metadata only.</p>
<ol>{''.join(versions)}</ol></section>
<section><h3>Development</h3>
<p>Latest GitHub release &nbsp; {release_links(repo, p['latest_release'])}</p>
<p>Inspected main &nbsp; {anchor(repo + '/tree/' + sha, sha[:10])}</p>
<p>{escape(' · '.join(p['languages']))}</p>
<p class="sw-note">{escape(p['code_licence'])}</p>
<h3>Evidence and reproduction</h3><ul>{links}</ul>
<h3>Verification scope</h3><p>{escape(p['formal_scope'])}</p>
<p class="sw-note">{escape(p['limitations'])}</p></section></div></article>'''


def mark(name):
    # Decorative paths only. No timing, simulation or measured data.
    paths = {
        'RSH': '<path d="M5 10C20 10 28 38 43 38M5 38C20 38 28 10 43 10M9 11V37M17 16V32M31 16V32M39 11V37"/>',
        'PROVENANCE': '<path d="M12 5H30L38 13V43H12ZM30 5V14H38M18 21H32M18 27H32M18 33L22 37L30 30"/>',
        'GALAXY': '<ellipse cx="24" cy="24" rx="22" ry="9" transform="rotate(-35 24 24)"/>'
                  '<ellipse cx="24" cy="24" rx="16" ry="6" transform="rotate(-60 24 24)"/>'
                  '<circle cx="24" cy="24" r="3" fill="currentColor"/>',
        'GLUBALL': '<path d="M24 31 C-7 12 10 1 24 15 C38 1 55 12 24 31 '
                   'C10 40 5 22 24 15 C43 22 38 40 24 31Z" transform="rotate(30 24 24)"/>'
                   '<ellipse cx="24" cy="24" rx="9" ry="19"/>',
        'NEXUS': '<path d="M24 3 42 14V34L24 45 6 34V14Z M24 3 6 34H42Z M6 14H42L24 45Z"/>',
        'OPT': '<path d="M5 37V9 M5 37H44 M10 13H18V22H25V28H39"/>'
               '<circle cx="18" cy="13" r="2"/><circle cx="25" cy="22" r="2"/><circle cx="39" cy="28" r="2"/>'
    }
    return ('<svg viewBox="0 0 48 48" width="42" height="42" fill="none" stroke="currentColor" '
            'stroke-width="1.5" aria-hidden="true">' + paths.get(name, '') + '</svg>')


def source_html(r, earlier=False):
    repo = 'https://github.com/' + r['repository']
    if 'tag' in r:
        kind, date = 'GitHub release', f'<time>{r["issued"]}</time> · '
        source = release_links(repo, r)
        if r.get('doi'):
            source += ' · DOI ' + anchor('https://doi.org/' + r['doi'], r['doi'])
    else:
        kind, date = 'Source snapshot', ''
        source = anchor(repo + '/tree/' + r['commit'], r['commit'][:12])
    resources = ''.join(anchor(link['url'], link['label']) for link in r.get('resources', []))
    credits = ''.join(f'<p><strong>{escape(c["name"])}</strong> · {escape(c["role"])}</p>'
                      for c in r['contributors'])
    version = r.get('tag') or r['commit'][:7]
    heading = f'<h3>Earlier edition · {version}</h3>' if earlier else f'<h2>{r["name"]} · {version}</h2>'
    return f'''<section data-edition="{r['id']}">
<header><div><p class="eyebrow">{escape(r['discipline'])} / {kind}</p>
{heading}</div><nav>{resources}{local_link(r, 'Cite record')}<a href="#collection">All projects ↑</a></nav></header>
<p class="sw-lede">{escape(r['summary'])}</p>
{credits}<p>Implementation by {escape(r['author'])} · {date}{escape(r['licence'])} · {r['id']}</p>
<p class="sw-source">Source {source} · {local_link(r, 'Evidence and limits')}</p>
<p class="sw-note">{escape(r['verification'])}</p></section>'''


def contribution_html(r):
    repo = 'https://github.com/' + r['repository']
    items = []
    for p in r['pulls']:
        pr = anchor(f"{repo}/pull/{p['number']}", f"PR #{p['number']} · {p['label']}")
        merge = anchor(repo + '/commit/' + p['merge'], p['merge'][:10])
        checks = ''
        if 'runs' in p:
            run = p['runs']['Core Tests']
            checks = ' · ' + anchor(f'{repo}/actions/runs/{run}', 'Core tests')
        items.append(f'''<li><h4>{pr}</h4><p>{escape(p['summary'])}</p>
<div class="sw-date">Merged {escape(p['merged_at'][:10])} · {merge}{checks}</div></li>''')
    if 'tag' in r:
        source = f"{release_links(repo, r)} · Published {r['published_at'][:10]} UTC"
    else:
        source = 'Merged into master · ' + anchor(repo + '/tree/' + r['commit'], 'Source after both changes')
    return f'''<article class="sw-project" id="{r.get('slug', r['name'])}" data-upstream="{r['name']}" tabindex="-1">
<header><div><p class="eyebrow">Upstream contributions / {r['id']}</p>
<h2>{r['name']}</h2></div><nav>{local_link(r, 'Cite contributions')}<a href="#collection">All projects ↑</a></nav></header>
<p class="sw-lede">{escape(r['summary'])}</p>
<p class="sw-source">{r['repository']} · {source}</p>
<div class="sw-columns sw-pulls"><ol>{''.join(items)}</ol></div>
<p class="sw-note">Each entry links to the discussion and merge commit. {local_link(r, 'Evidence and credits')}</p></article>'''


def directory_numbers(files):
    """Use the homepage's reviewed group order, including projects outside the observatory."""
    groups = re.findall(r'^\s*names:\s*(\[[^\]]*\])', files['app.js'].decode(), re.M)
    names = [name for group in groups for name in json.loads(group)]
    require(names and len(names) == len(set(names)) and
            f'id="total-nodes">{len(names)}</strong>'.encode() in files['index.html'],
            'project directory numbering mismatch')
    return {name: i for i, name in enumerate(names, 1)}


def apply_software(files, inputs, roster):
    require(not any(k.startswith(ROOT) for k in files), 'software output collision')
    data = join(inputs, roster, files)
    numbers = directory_numbers(files)

    def tile_detail(project, detail):
        number = numbers.get(project['name'])
        if number is None:
            return f'<small>{detail} →</small>'
        return f'<small data-number="{number}">#{number:02d} · {detail} →</small>'

    local = accessions.targets(files)
    files[PROJECTS] = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
    release_links_html, links, articles = [], [], []
    sources = data['source_snapshots'] + data['source_releases']
    for slug, editions in source_groups(sources).items():
        r = editions[0]
        edition = f"{r['tag']} · {r['issued']}" if 'tag' in r else 'Snapshot · ' + r['commit'][:7]
        release_links_html.append(f'''<a href="#{slug}" class="sw-tile"><strong>{r['name']}</strong>
<span>{escape(r['discipline'])}</span>{tile_detail(r, edition)}</a>''')
        sections = ''.join(source_html(record, earlier=i > 0) for i, record in enumerate(editions))
        articles.append(f'<article class="sw-project" id="{slug}" tabindex="-1">{sections}</article>')
    for p in data['projects']:
        slug = p['name'].lower()
        count = len(p['versions'])
        detail = f"{count} version{'s' if count != 1 else ''}"
        links.append(f'''<a href="#{slug}" class="sw-tile sw-{slug}"><strong>{p['name']}{mark(p['name'])}</strong>
<span>{escape(p['programme'])}</span>{tile_detail(p, detail)}</a>''')
        articles.append(project_html(p, local))
    upstream = data['upstream_contributions']
    for r in upstream:
        edition = r.get('tag') or 'Merged ' + r['pulls'][-1]['merged_at'][:10]
        links.append(f'''<a href="#{r.get('slug', r['name'])}" class="sw-tile"><strong>{r['name']}</strong>
<span>Upstream contributions</span><small>{len(r['pulls'])} PRs · {escape(edition)} →</small></a>''')
        articles.append(contribution_html(r))
    for p in [*sources, *data['projects'], *upstream]:
        records = [p['concept'], *p['versions']] if 'concept' in p else [p]
        for record in records:
            path = record['path']
            back = anchor('../../software/index.html#' + p.get('slug', p['name'].lower()), p['name'] + ' · Software observatory')
            require(files[path].count(b'</main>') == 1, 'ambiguous software reader')
            files[path] = files[path].replace(b'</main>', ('<nav>' + back + '</nav></main>').encode())
    observed = max(data['releases_observed_on'], data['snapshots_observed_on'], *(p['observed_on'] for p in upstream))
    body = f'''<section class="sw" id="collection"><p class="eyebrow">Research software / {observed}</p>
<h1>Software observatory</h1>
<p class="sw-lede">Find a release or source snapshot, inspect its code and cite the version you used.</p>
<div class="sw-tools"><form hidden role="search"><label for="sw-query">Filter projects</label>
<input id="sw-query" type="search" data-directory-size="{len(numbers)}" placeholder="Name, #number, language, version or DOI">
<button type="reset">Clear</button><span role="status"></span></form>
<a href="projects.json">Project data (JSON)</a></div>
<nav class="sw-grid sw-releases" aria-label="Source snapshots and tagged releases">{''.join(release_links_html)}</nav>
<nav class="sw-grid" aria-label="Software families and upstream contributions">{''.join(links)}</nav>
<p class="sw-note">Citations work offline. Source links and demos need a connection.
Snapshots identify a Git commit. Tagged releases include a publication date. Each DOI family lists its registry review date.</p>
{''.join(articles)}<p><a href="../find/index.html">Search all research</a></p></section>'''
    files[INDEX] = page('Software observatory', body,
                        '<link rel="stylesheet" href="software.css"><script defer src="software.js"></script>')
    for name in ('software.css', 'software.js'):
        files[ROOT + name] = (HERE / name).read_bytes()
