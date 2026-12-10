# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
import inventory as lib


class InventoryTests(unittest.TestCase):
    def scan(self, *rows):
        return lib.observations([(f'page 1, line {i}',s) for i,s in enumerate(rows,1)], [], 'Alex Researcher')

    def test_cover_citation_and_collection_roles(self):
        o=self.scan('An example','Alex Researcher','Posted on 2 Jan 2020 | CC-BY 4.0 | https://doi.org/10.5555/demo/v1 | Preprint',
                    'Primary DOI for All 12 PDFs: 10.5555/series','References','10.5555/cited.')
        self.assertEqual({(m['value'],m['scope']) for m in o['mentions'] if m['kind']=='doi'},
                         {('10.5555/demo/v1','platform preprint banner'),('10.5555/series','collection DOI statement'),
                          ('10.5555/cited','reference-section')})

    def test_review_roles_preserved(self):
        o=self.scan('Formal Peer Review Report','Manuscript Title: Example','Authors: A Smith & B Jones','Reviewer: Alex Researcher')
        self.assertTrue(o['review_context'])
        self.assertEqual([r['role_label'] for r in o['credit_observations']],['Authors','Reviewer'])
        self.assertEqual(o['credit_observations'][0]['lines'][0]['text'],'A Smith & B Jones')

    def test_cover_and_next_page_roles_do_not_merge(self):
        o=lib.observations([('page 1, line 1','Alex Researcher'),('page 1, line 2','Posted on 2 May — CC-BY 4.0 — https://doi.org/10.5555/test'),
                            ('page 2, line 1','Actual title'),('page 2, line 2','Authors: Someone & Alex Researcher')],[],'Alex Researcher')
        self.assertEqual(o['opening_title_candidate'][0]['text'],'Actual title')
        self.assertEqual(o['credit_observations'][0]['role_label'],None)
        self.assertEqual(o['second_page_opening']['credit_observations'][0]['role_label'],'Authors')

    def test_reference_url_and_identifier_checksum(self):
        o=self.scan('Sources: https://github.com/example/project https://github.com.evil.invalid/user and https://creativecommons.org/licenses/by/4.0/',
                    '0000-0002-1825-0097 0000-0002-1825-0098')
        self.assertEqual([m['value'] for m in o['mentions'] if m['kind']=='repository_url'],['https://github.com/example/project'])
        self.assertEqual({m['value']:m['checksum_valid'] for m in o['mentions'] if m['kind']=='orcid'},
                         {'0000-0002-1825-0097':True,'0000-0002-1825-0098':False})
        self.assertTrue(any(m['kind']=='licence_url' for m in o['mentions']))

    def test_doi_suffix_parentheses(self):
        self.assertEqual(lib.trim_doi('10.5555/example(2)).'),'10.5555/example(2)')

    def test_reject_unsafe_or_ambiguous_xml(self):
        stream=io.BytesIO()
        with ZipFile(stream,'w') as z:z.writestr('word/document.xml','<!DOCTYPE x [<!ENTITY expand "x">]><x/>')
        with self.assertRaisesRegex(ValueError,'XML declarations'):lib.source_text('.docx',stream.getvalue())

    def test_private_output_and_digest_pins(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'out.json'
            lib.output(f,{'ok':True},[])
            with self.assertRaises(FileExistsError):lib.output(f,{},[])
            with self.assertRaisesRegex(ValueError,'outside source'):lib.output(f,{},[Path(t)])
            with self.assertRaisesRegex(ValueError,'digest'):lib.load_pinned(f,'0'*64)

    def test_exact_byte_join_preserves_per_occurrence_holds(self):
        import argparse
        import json
        from contextlib import redirect_stdout
        marker='a'*64
        def artifact(label):
            return {'collection':label,'path':'record.txt','bytes':19,'sha256':marker,'parser':'PASS',
                    'public_admission':False,'mentions':[{'kind':'doi','value':'10.5555/cited','scope':'reference-section'}]}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def make(name,doc):
                f=root/name
                f.write_text(json.dumps(doc))
                return [f,lib.sha(f.read_bytes())]
            args=argparse.Namespace(extract=make('ex',{'schema':'qsol.private.lost-library.extraction.v1','occurrences':[artifact('a'),artifact('b')]}),
                master=make('m',{'members':[{'path':'pack!/sample','basis':'nested','sha256':marker,'bytes':19}],'limits':[],'scope':'fixture'}),
                vault=make('v',{'occurrences':[{'source_path':'separate','disposition':'published in earlier edition','occurrence_id':'prior','bytes':19,'sha256':marker}]}),
                audit=make('a',{'records':[{'doi':'10.5555/cited','status':'conflict','source_record_id':'record','held_review':True}]}),out=root/'out')
            with redirect_stdout(io.StringIO()):lib.compare(args)
            out=json.loads(args.out.read_bytes())
            self.assertEqual(out['counts']['distinct_content_hashes'],1)
            self.assertEqual(len(out['exact_duplicate_groups']),1)
            self.assertEqual(out['shared_labelled_doi_review_candidates'],[])
            for row in out['occurrences']:
                self.assertFalse(row['public_admission'])
                self.assertEqual(len(row['master_matches']),1)
                self.assertEqual(len(row['vault_matches']),1)
                self.assertEqual(row['audit_doi_crosswalk'][0]['registry_audit_records'][0]['status'],'conflict')
