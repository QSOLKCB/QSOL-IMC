# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Project a reviewed website edition of unchanged originals into the Pages stage."""
from collections import defaultdict
import hashlib
from html import escape
from io import BytesIO
import json
import os
from pathlib import PurePosixPath
import posixpath
import re
import stat
from urllib.parse import urlsplit
import zipfile


BASE = 'research/full-text'
ADMISSION = BASE + '/admission.json'
CATALOGUE = 'research/publications/records.json'
POLICY_KEY = 'full_text_admission_sha256'
STATUS = 'Approved for website redistribution'
NOTICE = BASE + '/licenses/MPL-2.0.txt'
ARCHIVE_PERMISSION = 'Owner-authorized website distribution'
TYPES = {
    'pdf': 'application/pdf', 'zip': 'application/zip', 'tex': 'application/x-tex',
    'bib': 'application/x-bibtex', 'txt': 'text/plain', 'csv': 'text/csv',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
}
LICENCES = {
    'CC-BY-4.0': 'https://creativecommons.org/licenses/by/4.0/',
    'MPL-2.0': 'https://www.mozilla.org/MPL/2.0/',
    ARCHIVE_PERMISSION: None,
}
ARTIFACT_FIELDS = set('section artifact_id publication_ids sha256 bytes media_type artifact_type title '
                      'ordered_creators catalogue_contributors doi edition registry_publication_date source '
                      'source_url licence licence_url terms original preservation public_destination '
                      'redistribution_approval_ref review_status original_filename version_note member_inventory issue related_repository depositor_checksum_manifest printed_credits terms_source'.split())
MAX_ZIP_MEMBERS = 4096
MAX_EXPANDED_BYTES = 128 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def is_hash(value):
    return isinstance(value, str) and bool(re.fullmatch('[a-f0-9]{64}', value))


def text(value):
    return isinstance(value, str) and bool(value.strip()) and not any(ord(c) < 32 for c in value)


def public_url(value):
    if not text(value) or any(c.isspace() or c in '\\<>"' for c in value):
        return False
    url = urlsplit(value)
    return url.scheme == 'https' and bool(url.hostname) and not (url.username or url.password)


def source_bytes(root, name, expected_hash, size=None, *, prefix=('research', 'full-text')):
    """Open via directory descriptors so a linked parent cannot change the source."""
    require(is_hash(expected_hash), 'invalid reviewed SHA-256')
    parts = PurePosixPath(name).parts
    require(name == '/'.join(parts) and parts[:len(prefix)] == prefix and '..' not in parts,
            'noncanonical full-text source')
    directory = os.open(root, os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_NOFOLLOW | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], os.O_NOFOLLOW | os.O_NONBLOCK | os.O_RDONLY, dir_fd=directory)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'linked or special full-text source')
            require(size is None or (type(size) is int and size > 0 and info.st_size == size),
                    'full-text size differs')
            data = stream.read()
    finally:
        os.close(directory)
    require(digest(data) == expected_hash and (size is None or len(data) == size), 'full-text fixity differs')
    return data


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate public manifest key')
        result[key] = value
    return result


def check_fields(row, by_id, decisions):
    require(isinstance(row, dict) and set(row) <= ARTIFACT_FIELDS, 'unknown artifact fields')
    h = row.get('sha256')
    require(is_hash(h) and row.get('artifact_id') == 'sha256-' + h, 'invalid artifact identity')
    require(row.get('review_status') == STATUS and row.get('redistribution_approval_ref') in decisions and
            row.get('original') is True, 'missing affirmative exact-edition approval')
    for key in ('title', 'artifact_type', 'source', 'doi'):
        require(text(row.get(key)), 'missing public artifact field: '+key)
    for key in ('edition', 'issue', 'registry_publication_date', 'version_note', 'original_filename'):
        require(row.get(key) is None or text(row[key]), 'invalid public artifact field: '+key)
    for key in ('ordered_creators', 'publication_ids', 'terms'):
        require(isinstance(row.get(key), list) and row[key] and all(text(v) for v in row[key]),
                'missing public artifact list: '+key)
    credits = row.get('printed_credits', [])
    require(isinstance(credits, list) and all(isinstance(c, dict) and set(c) == {'role', 'name'}
            and text(c['role']) and text(c['name']) for c in credits), 'invalid printed credits')
    require(len(set(row['publication_ids'])) == len(row['publication_ids']) and
            all(key in by_id and by_id[key]['doi'] == row['doi'] for key in row['publication_ids']),
            'artifact publication ID and DOI disagree')
    for key in row['publication_ids']:
        require(row.get('registry_publication_date') == by_id[key].get('publication_date'),
                'artifact registry date differs from the cited catalogue')
        require(row.get('catalogue_contributors', []) == by_id[key].get('contributors', []),
                'artifact catalogue contributor roles differ from source')
    require('section' not in row or row['section'] in ('005A','005B','005C','005E'), 'invalid edition section')
    require(public_url(row.get('source_url')), 'unsafe artifact source URL')
    if 'related_repository' in row:
        require(public_url(row['related_repository']) and urlsplit(row['related_repository']).hostname == 'github.com',
                'invalid related source repository')

    require(row.get('licence') in LICENCES and 'licence_url' in row and row['licence_url'] == LICENCES[row['licence']],
            'missing or inconsistent reviewed terms')
    if 'terms_source' in row:
        require(row['terms_source'] == 'https://doi.org/' + row['doi'], 'terms source differs from work record')
    for item in row.get('preservation', []):
        require(isinstance(item, dict) and set(item) == {'item','member','package_sha256'} and
                public_url(item['item']) and text(item['member']) and is_hash(item['package_sha256']),
                'invalid preservation source')
    name = row.get('public_destination','')
    ext = name.rsplit('.',1)[-1]
    require(ext in TYPES and name == f'{BASE}/files/{h}.{ext}' and row.get('media_type') == TYPES[ext],
            'noncanonical artifact destination or media type')
    require(type(row.get('bytes')) is int and row['bytes'] > 0, 'invalid artifact size')
    require('member_inventory' not in row or ext == 'zip', 'member inventory requires a ZIP package')
    return name


def zip_members(data, supplied):
    """Check regular members without restoring or executing their contents."""
    actual = []
    seen = set()
    total = 0
    if supplied is not None:
        require(isinstance(supplied, list), 'invalid ZIP inventory')
        for row in supplied:
            require(isinstance(row, dict) and set(row) == {'path','bytes','sha256','licence'} and
                    text(row['path']) and is_hash(row['sha256']) and type(row['bytes']) is int and
                    row['bytes'] >= 0 and text(row['licence']), 'invalid ZIP member declaration')
    declared = {r['path']:r for r in (supplied or [])}
    require(len(declared) == len(supplied or []), 'duplicate declared ZIP member')
    with zipfile.ZipFile(BytesIO(data)) as package:
        members = package.infolist()
        require(len(members) <= MAX_ZIP_MEMBERS, 'ZIP member-count limit exceeded')
        for info in members:
            name = info.orig_filename
            clean = name.removesuffix('/')
            require(text(clean) and '\\' not in clean and ':' not in clean and not clean.startswith('/') and
                    all(part not in ('', '.', '..') for part in clean.split('/')) and clean not in seen,
                    'unsafe or duplicate ZIP member')
            seen.add(clean)
            mode = stat.S_IFMT(info.external_attr >> 16)
            require(not info.flag_bits & 1 and mode in (0, stat.S_IFDIR if info.is_dir() else stat.S_IFREG),
                    'unsupported or linked ZIP member')
            if info.is_dir():
                continue
            total += info.file_size
            require(total <= MAX_EXPANDED_BYTES, 'ZIP inspection size limit exceeded')
            with package.open(info) as member:
                check = hashlib.file_digest(member,'sha256').hexdigest()
            item = dict(path=clean, bytes=info.file_size, sha256=check)
            if supplied is not None:
                require(clean in declared and all(declared[clean][k] == v for k,v in item.items()),
                        'ZIP contents differ from reviewed member inventory')
                item['licence'] = declared[clean]['licence']
            actual.append(item)
    require(supplied is None or {r['path'] for r in actual} == set(declared), 'incomplete ZIP member inventory')
    return sorted(actual, key=lambda r:r['path'])


def verify_depositor_checksums(data, members, manifest_path):
    actual = {m['path']:m['sha256'] for m in members}
    require(manifest_path in actual, 'missing depositor checksum manifest')
    with zipfile.ZipFile(BytesIO(data)) as package:
        raw_checks = package.read(manifest_path).decode('utf-8')
    matched = set()
    for line in raw_checks.splitlines():
        if not line or line.startswith('#'):
            continue
        entry = re.fullmatch(r'([0-9a-f]{64}) [ *](.+)', line)
        require(entry and entry[2] not in matched and actual.get(entry[2]) == entry[1],
                'depositor checksum differs from ZIP member')
        matched.add(entry[2])
    require(matched, 'empty depositor checksum manifest')


def relative(page_path, target):
    return posixpath.relpath(target, posixpath.dirname(page_path))


def file_card(row, here, members):
    link = escape(relative(here,row['public_destination']), quote=True)
    title = escape(row['title'])
    kind = escape(row['artifact_type'])
    ext = row['public_destination'].rsplit('.',1)[-1]
    label = 'Download ' + ext.upper()
    if ext == 'zip':
        label = 'Download original deposit' if row['artifact_type'] == 'verified original submission package' else 'Download deposit package'
    elif row['artifact_type'].startswith('supplementary'):
        label = f'Download supplementary material ({ext.upper()})'
    anchors = [f'<a href="{link}" download>{label}</a>']
    if ext == 'pdf':
        anchors.insert(0,f'<a href="{link}">Read PDF</a>')
    fields = [('Creators', ', '.join(row['ordered_creators']))]
    fields.extend((escape(c['role']), c['name']) for c in row.get('printed_credits', []))
    fields.extend([('Publication date', row.get('registry_publication_date')),
              ('Edition', row.get('edition')), ('Issue', row.get('issue')), ('Version note',row.get('version_note')),
              ('Size', f"{row['bytes']:,} bytes"), ('SHA-256', row['sha256'])])
    info = ''.join(f'<dt>{key}</dt><dd>{escape(value)}</dd>' for key,value in fields if value)
    label = escape(row['licence'])
    if row['licence_url']:
        label = f'<a href="{escape(row["licence_url"], quote=True)}">{label}</a>'
    notice = label + ' · ' + escape(' '.join(row['terms']))
    if 'terms_source' in row:
        notice += f' · <a href="{escape(row["terms_source"], quote=True)}">Work record and licence</a>'
    if row['licence'] == 'MPL-2.0':
        notice += f' · <a href="{relative(here,NOTICE)}">Accompanying licence text</a>'
    inventory = ''
    if members:
        items = ''.join(f'<li><code>{escape(m["path"])}</code> · {m["bytes"]:,} bytes · '
                        f'SHA-256 <code>{m["sha256"]}</code> · '
                        f'{escape(m.get("licence","Individual terms unspecified"))}</li>' for m in members)
        inventory = f'<details><summary>ZIP member inventory ({len(members)})</summary><ul>{items}</ul></details>'
    if 'depositor_checksum_manifest' in row:
        inventory += f'<p>Verified the depositor SHA-256 entries in <code>{escape(row["depositor_checksum_manifest"])}</code> against their ZIP members.</p>'
    if 'related_repository' in row:
        inventory += f'<p><a href="{escape(row["related_repository"], quote=True)}">View related source repository</a></p>'
    preservation = ''.join(f'<p><a href="{escape(p["item"],quote=True)}">Preserved edition</a> · '
                           f'<code>{escape(p["member"])}</code> · package SHA-256 <code>{p["package_sha256"]}</code></p>'
                           for p in row.get('preservation',[]))
    return (f'<section class="artifact-card"><h3>{title}</h3><p>{kind} · Unchanged original</p>'
            f'<p>{" · ".join(anchors)}</p><dl>{info}<dt>Source</dt><dd>'
            f'<a href="{escape(row["source_url"],quote=True)}">{escape(row["source"])}</a></dd>'
            f'<dt>Terms</dt><dd>{notice}</dd></dl>{inventory}{preservation}</section>')


def add_reader_views(files, by_id, artifacts):
    updates = {}
    by_publication = defaultdict(list)
    for row, members in artifacts:
        for key in row['publication_ids']:
            by_publication[key].append((row,members))
    route_cards = defaultdict(dict)
    for key, group in by_publication.items():
        detail = f'research/publications/{key}/index.html'
        html = files[detail].decode().replace('Manuscript distribution requires separate rights review.',
                                              'Website admission applies to the exact files listed below.')
        anchor = '</section></main>'
        require(html.count(anchor)==1, 'unrecognized publication detail layout')
        cards = ''.join(file_card(r,detail,m) for r,m in group)
        updates[detail] = html.replace(anchor, '<section id="research-artifacts" aria-label="Approved files"><h2>Available files</h2>'
                                       +cards+'</section>'+anchor).encode()
        record = by_id[key]
        routes = []
        if record['resource_type'] in ('Preprint','posted-content'):
            routes.append('preprints/index.html')
        if record['resource_type'] in ('JournalArticle','ConferencePaper'):
            routes.append('papers/index.html')
        if re.fullmatch(r'10\.5281/zenodo\.\d+',record.get('doi') or ''):
            routes.append('deposits/index.html')
        for path in routes:
            route_cards[path][key] = ''.join(file_card(r,path,m) for r,m in group)
    for path, groups in route_cards.items():
        html=files[path].decode()
        marker=re.compile(r'(<article data-record="(qsol-r\d+)">)(.*?)(</article>)',re.S)
        counts=defaultdict(int)
        def insert(match):
            key=match[2]
            counts[key]+=1
            return match[1]+match[3]+groups.get(key,'')+match[4]
        html=marker.sub(insert, html)
        require(all(counts[k]==1 for k in groups), 'missing or duplicate reader card anchor')
        updates[path]=html.encode()
    return updates


def apply_full_text(root, files, policy, *, render=True):
    """Add only reviewed local originals; a missing policy preserves the baseline edition."""
    tree = root/BASE
    pin = policy.get(POLICY_KEY)
    if pin is None:
        require(not os.path.lexists(tree), 'full-text sources have no reviewed admission policy')
        return
    receipts = policy.get('full_text_approval_sha256')
    if isinstance(receipts, str):
        receipts = [receipts]
    require(isinstance(receipts, list) and receipts and all(is_hash(v) for v in receipts),
            'missing reviewed owner decision digest')
    decisions = {'sha256:'+h for h in receipts}
    raw = source_bytes(root, ADMISSION, pin)
    manifest = json.loads(raw, object_pairs_hook=unique_keys)
    require(set(manifest) <= {'schema','catalogue_sha256','artifacts','accompanying_licence_file'} and
            manifest.get('schema') == 'qsol.public.full-text-admission.v1' and
            digest(files[CATALOGUE]) == manifest.get('catalogue_sha256') and
            isinstance(manifest.get('artifacts'), list) and manifest['artifacts'], 'invalid public full-text manifest or catalogue binding')
    by_id = {r['id']:r for r in json.loads(files[CATALOGUE])['records']}
    output = {ADMISSION:raw}
    artifacts=[]
    hashes=set()
    for row in manifest['artifacts']:
        name = check_fields(row,by_id,decisions)
        require(row['sha256'] not in hashes, 'duplicate local byte identity')
        hashes.add(row['sha256'])
        data = source_bytes(root,name,row['sha256'],row['bytes'])
        if name.endswith('.pdf'):
            require(data.startswith(b'%PDF-'), 'invalid original PDF signature')
        members = zip_members(data,row.get('member_inventory')) if name.endswith('.zip') else []
        if 'depositor_checksum_manifest' in row:
            require(name.endswith('.zip'), 'depositor checksums require a ZIP package')
            verify_depositor_checksums(data, members, row['depositor_checksum_manifest'])

        artifacts.append((row,members))
        output[name] = data
    notice = manifest.get('accompanying_licence_file')
    if any(r['licence']=='MPL-2.0' for r,_ in artifacts):
        require(isinstance(notice,dict), 'missing accompanying MPL licence')
    if notice is not None:
        require(isinstance(notice,dict) and set(notice) <= {'sha256','bytes','source','git_blob','public_destination','applies_to'} and
                notice.get('public_destination')==NOTICE and public_url(notice.get('source')), 'invalid accompanying licence declaration')
        data=source_bytes(root,NOTICE,notice['sha256'],notice['bytes'])
        if 'git_blob' in notice:
            header=f'blob {len(data)}\0'.encode()
            require(hashlib.sha1(header+data).hexdigest()==notice['git_blob'], 'licence source Git blob differs')
        output[NOTICE]=data
    expected = set(output)
    expected_dirs = {p.as_posix() for name in expected for p in PurePosixPath(name).parents
                     if p.as_posix().startswith(BASE+'/')}
    for member in tree.rglob('*'):
        path = member.relative_to(root).as_posix()
        mode = member.lstat().st_mode
        require((stat.S_ISREG(mode) and path in expected) or (stat.S_ISDIR(mode) and path in expected_dirs),
                'unexpected or linked full-text entry')
    require(not expected.intersection(files), 'public stage path collision')
    if render:
        output.update(add_reader_views(files,by_id,artifacts))
    files.update(output)
    return artifacts
