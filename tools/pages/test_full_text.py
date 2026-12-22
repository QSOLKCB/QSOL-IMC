# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Synthetic website admission and reader tests. All original-file content is invented."""
from io import BytesIO
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile

from full_text import ADMISSION, ARCHIVE_PERMISSION, BASE, CATALOGUE, LICENCES, NOTICE, POLICY_KEY, STATUS, TYPES
from full_text import apply_full_text, digest, verify_depositor_checksums, zip_members
import accessions
from stage import POLICY, ROOT, stage


def encoded(value):
    return (json.dumps(value,ensure_ascii=False)+'\n').encode()


class FullTextTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'checkout'
        self.root.mkdir()
        self.decision=digest(b'Synthetic exact website decision')
        self.record={'id':'qsol-r0001','doi':'10.5281/zenodo.1234','resource_type':'JournalArticle',
                     'publication_date':'2025-06-07','contributors':[]}
        self.artifact=b'%PDF-1.4\n%synthetic binary\xff\xfe\n%%EOF\n'
        self.detail='research/publications/qsol-r0001/index.html'
        route=b'<article data-record="qsol-r0001"><h2>Test</h2></article>'
        self.files={CATALOGUE:encoded({'records':[self.record]}), self.detail:b'<main><section></section></main>',
                    'papers/index.html':route,'deposits/index.html':route,'preprints/index.html':b'<p>Other</p>'}
        self.row=self.make_row(self.artifact,'pdf')
        self.policy={'full_text_approval_sha256':self.decision}
        self.manifest={'schema':'qsol.public.full-text-admission.v1','catalogue_sha256':digest(self.files[CATALOGUE]),
                       'artifacts':[self.row]}

    def write(self,path,data):
        target=self.root/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        return target

    def make_row(self,data,ext):
        h=digest(data)
        dest=f'{BASE}/files/{h}.{ext}'
        self.write(dest,data)
        return dict(artifact_id='sha256-'+h,sha256=h,bytes=len(data),public_destination=dest,media_type=TYPES[ext],
                    original=True, title='Synthetic <title>',artifact_type='original '+ext.upper(),
                    section='005A',doi=self.record['doi'],publication_ids=[self.record['id']],ordered_creators=['A & B','C'],
                    edition='v1', issue='2', registry_publication_date=self.record['publication_date'],
                    source='Synthetic test',source_url='https://example.org/edition',
                    licence='CC-BY-4.0',licence_url=LICENCES['CC-BY-4.0'],terms=['Retain attribution.'],
                    review_status=STATUS,redistribution_approval_ref='sha256:'+self.decision)

    def pin(self):
        data=encoded(self.manifest)
        self.write(ADMISSION,data)
        self.policy[POLICY_KEY]=digest(data)

    def test_approved_views_preserve_catalogue_and_include_readable_evidence(self):
        self.pin()
        before=self.files[CATALOGUE]
        apply_full_text(self.root,self.files,self.policy)
        self.assertEqual(self.files[CATALOGUE],before)
        self.assertEqual(self.files[self.row['public_destination']],self.artifact)
        for path in (self.detail,'papers/index.html','deposits/index.html'):
            html=self.files[path].decode()
            for field in ('Read PDF','Download PDF',self.row['sha256'],'A &amp; B, C','2025-06-07','Retain attribution.',
                          'CC-BY-4.0','<dd>2</dd>','<dd>v1</dd>','&lt;title&gt;','Unchanged original'):
                self.assertIn(field,html)
        self.assertIn('id="research-artifacts"',self.files[self.detail].decode())
        self.assertNotIn(b'Download',self.files['preprints/index.html'])

    def test_unbound_manifest_bytes_ids_dates_approvals_and_destinations_rejected(self):
        for fields in ({'sha256':'a'*64},{'public_destination':'research/full-text/files/../other.pdf'},
                       {'bytes':0},{'bytes':len(self.artifact)+1},{'publication_ids':['qsol-r2222']},
                       {'doi':'10.5281/zenodo.9999'},{'registry_publication_date':'1991-01-01'},
                       {'review_status':'Awaiting approval'},{'redistribution_approval_ref':None},
                       {'redistribution_approval_ref':'sha256:'+'b'*64},{'source_url':'file:///private'},
                       {'licence_url':'https://example.org/incorrect'},{'private_source_path':'redacted/test'},
                       {'original':False},{'media_type':'text/html'}):
            with self.subTest(fields=fields):
                self.manifest['artifacts']=[dict(self.row,**fields)]
                self.pin()
                with self.assertRaises(ValueError):
                    apply_full_text(self.root,self.files,self.policy)
        self.manifest['artifacts']=[self.row]
        self.pin()
        self.policy[POLICY_KEY]='0'*64
        with self.assertRaisesRegex(ValueError,'fixity'):
            apply_full_text(self.root,self.files,self.policy)
        self.manifest['catalogue_sha256']='0'*64
        self.pin()
        with self.assertRaisesRegex(ValueError,'catalogue binding'):
            apply_full_text(self.root,self.files,self.policy)

    def test_new_section_retains_the_earlier_decision(self):
        new_pdf = b'%PDF-1.4\n%part of a later edition\n%%EOF\n'
        new_row = self.make_row(new_pdf, 'pdf')
        new_decision = digest(b'Separate decision for a later edition')
        new_row.update(section='005E', redistribution_approval_ref='sha256:' + new_decision)
        self.manifest['artifacts'].append(new_row)
        self.pin()
        for single_decision in (self.decision, new_decision):
            self.policy['full_text_approval_sha256'] = [single_decision]
            with self.assertRaisesRegex(ValueError, 'exact-edition approval'):
                apply_full_text(self.root, self.files, self.policy)
        self.policy['full_text_approval_sha256'] = [self.decision, new_decision]
        apply_full_text(self.root, self.files, self.policy)
        self.assertEqual(self.files[self.row['public_destination']], self.artifact)
        self.assertEqual(self.files[new_row['public_destination']], new_pdf)

    def test_owner_permission_and_printed_review_credit(self):
        self.row.update(licence=ARCHIVE_PERMISSION, licence_url=None,
                        terms=['The author authorizes this archive to distribute the unchanged file.'],
                        terms_source='https://doi.org/' + self.record['doi'],
                        ordered_creators=['A. Writer'], printed_credits=[{'name':'A & B', 'role':'Reviewer'}])
        self.pin()
        applied = self.files.copy()
        apply_full_text(self.root, applied, self.policy)
        card = applied[self.detail].decode()
        self.assertIn('<dt>Reviewer</dt><dd>A &amp; B</dd>', card)
        self.assertIn('<dt>Creators</dt><dd>A. Writer</dd>', card)
        self.assertIn(ARCHIVE_PERMISSION + ' · ' + self.row['terms'][0], card)
        self.assertIn(f'<a href="{self.row["terms_source"]}">Work record and licence</a>', card)
        self.assertNotIn('creativecommons.org', card)
        for fields in ({'licence_url':LICENCES['CC-BY-4.0']}, {'licence':'CC-BY-4.0'},
                       {'terms_source':'https://doi.org/10.5281/zenodo.9999'},
                       {'ordered_creators':[]}, {'printed_credits':[{'role':'Reviewer'}]}):
            with self.subTest(fields=fields):
                self.manifest['artifacts'] = [dict(self.row, **fields)]
                self.pin()
                with self.assertRaises(ValueError):
                    apply_full_text(self.root, self.files, self.policy)

    def test_absence_unlisted_file_duplicate_and_changed_bytes(self):
        absent=self.root.parent/'empty'
        absent.mkdir()
        original=dict(self.files)
        apply_full_text(absent,self.files,{})
        self.assertEqual(self.files,original)
        with self.assertRaisesRegex(ValueError,'no reviewed'):
            apply_full_text(self.root,self.files,{})
        self.pin()
        extra=self.write(BASE+'/files/extra.pdf', b'not reviewed')
        with self.assertRaisesRegex(ValueError,'unexpected'):
            apply_full_text(self.root,self.files,self.policy)
        extra.unlink()
        self.manifest['artifacts'].append(self.row)
        self.pin()
        with self.assertRaisesRegex(ValueError,'duplicate local'):
            apply_full_text(self.root,self.files,self.policy)
        self.manifest['artifacts'].pop()
        self.pin()
        self.write(self.row['public_destination'], self.artifact[::-1])
        with self.assertRaisesRegex(ValueError,'fixity'):
            apply_full_text(self.root,self.files,self.policy)

    def test_linked_sources_and_parent_directories_rejected(self):
        self.pin()
        path=self.root/self.row['public_destination']
        outside=self.root.parent/'outside'
        path.rename(outside)
        path.symlink_to(outside)
        with self.assertRaises((ValueError,OSError)):
            apply_full_text(self.root,self.files,self.policy)
        path.unlink()
        os.link(outside,path)
        with self.assertRaisesRegex(ValueError,'linked'):
            apply_full_text(self.root,self.files,self.policy)
        path.unlink()
        outside.rename(path)
        parent=path.parent
        parent.rename(self.root.parent/'moved')
        parent.symlink_to(self.root.parent/'moved',target_is_directory=True)
        with self.assertRaises((ValueError,OSError)):
            apply_full_text(self.root,self.files,self.policy)

    def test_zip_inventory_and_local_notice_checked(self):
        buf=BytesIO()
        content=b'synthetic deposited notes'
        with zipfile.ZipFile(buf,'w') as z:
            z.writestr('docs/readme.txt',content)
        row=self.make_row(buf.getvalue(),'zip')
        row.update(licence='MPL-2.0',licence_url=LICENCES['MPL-2.0'],
                   member_inventory=[dict(path='docs/readme.txt',bytes=len(content),sha256=digest(content),licence='MPL-2.0')])
        self.manifest['artifacts'].append(row)
        self.pin()
        with self.assertRaisesRegex(ValueError,'missing accompanying MPL'):
            apply_full_text(self.root,self.files,self.policy)
        notice=b'Synthetic licence fixture; not a redistribution grant.'
        self.write(NOTICE,notice)
        self.manifest['accompanying_licence_file']=dict(sha256=digest(notice),bytes=len(notice),
                                                         git_blob=hashlib.sha1(f'blob {len(notice)}\0'.encode()+notice).hexdigest(),
                                                         public_destination=NOTICE,source='https://example.org/terms')
        self.pin()
        fresh=dict(self.files)
        apply_full_text(self.root,fresh,self.policy)
        for token in ('ZIP member inventory (1)','docs/readme.txt',digest(content),'Accompanying licence text'):
            self.assertIn(token,fresh[self.detail].decode())
        expected_blob=self.manifest['accompanying_licence_file']['git_blob']
        self.manifest['accompanying_licence_file']['git_blob']='0'*40
        self.pin()
        with self.assertRaisesRegex(ValueError,'licence source Git blob'):
            apply_full_text(self.root,self.files,self.policy)
        self.manifest['accompanying_licence_file']['git_blob']=expected_blob
        row['member_inventory'][0]['sha256']='0'*64
        self.pin()
        with self.assertRaisesRegex(ValueError,'ZIP contents differ'):
            apply_full_text(self.root,self.files,self.policy)

    def test_depositor_checksum_must_match_member(self):
        data = b'synthetic source'
        for expected in (digest(data), '0' * 64):
            stream = BytesIO()
            with zipfile.ZipFile(stream, 'w') as out:
                out.writestr('source.txt', data)
                out.writestr('SHA256SUMS', expected + '  source.txt\n')
            archive = stream.getvalue()
            members = zip_members(archive, None)
            if expected == digest(data):
                verify_depositor_checksums(archive, members, 'SHA256SUMS')
            else:
                with self.assertRaisesRegex(ValueError, 'depositor checksum differs'):
                    verify_depositor_checksums(archive, members, 'SHA256SUMS')

    def test_failed_reader_join_does_not_change_existing_pages(self):
        self.files['papers/index.html']=b'<article>Missing record marker</article>'
        before=dict(self.files)
        self.pin()
        with self.assertRaisesRegex(ValueError,'card anchor'):
            apply_full_text(self.root,self.files,self.policy)
        self.assertEqual(self.files,before)

    def test_full_stage_with_synthetic_pdf(self):
        policy=json.loads(POLICY.read_bytes())
        policy.pop("academia_manifest_sha256", None)  # Exercise the preceding edition in isolation.
        required=set(policy['copy'])|set(policy['input_only'])|{'tools/distribution/grand-library-allowlist.json'}
        required.update(n for n in ('preservation/mirrors.json','CITATION.cff') if (ROOT/n).is_file())
        required.update(accessions.download_path(row) for row in json.loads((ROOT/accessions.INDEX).read_bytes())['records']
                        if row['id'] in policy.get('accession_downloads', {}))
        for name in required:
            self.write(name,(ROOT/name).read_bytes())
        edition='research/editions/grand-library'
        shutil.copytree(ROOT/edition,self.root/edition)
        roster=(self.root/edition/CATALOGUE).read_bytes()
        actual=next(r for r in json.loads(roster)['records'] if r['resource_type']=='posted-content')
        self.row.update(publication_ids=[actual['id']],doi=actual['doi'],registry_publication_date=actual['publication_date'],
                        catalogue_contributors=actual.get('contributors',[]))
        self.manifest['catalogue_sha256']=digest(roster)
        self.pin()
        policy.update(self.policy)
        output=self.root.parent/'staged'
        receipt=stage(self.root,output,policy)
        self.assertEqual(receipt['result'],'pass')
        self.assertEqual((output/CATALOGUE).read_bytes(),roster)
        self.assertEqual((output/self.row['public_destination']).read_bytes(),self.artifact)
        detail=output/f'research/publications/{actual["id"]}/index.html'
        self.assertIn('id="research-artifacts"',detail.read_text())
        self.assertIn('Download PDF',(output/'preprints/index.html').read_text())


if __name__ == '__main__':
    unittest.main()
