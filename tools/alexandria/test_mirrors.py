# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
import mirrors as m


class MirrorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src=self.root/"input"
        self.src.mkdir()
        self.plan={"key":"EXAMPLE","edition":"1","metadata":{"identifier":"qsol-example-1","title":"Synthetic edition","creator":"Example",
                   "description":"Fixture","subject":["fixture"],"mediatype":"texts","rights":"Example reviewed terms"},"files":[]}
        for name in ("README.md","CITATION.cff","example.txt"):
            data=(name+"\n").encode()
            (self.src/name).write_bytes(data)
            self.plan["files"].append(dict(path=name,bytes=len(data),sha256=m.sha(data),provenance="test fixture",applicable_terms="CC0-1.0",
                                           redistribution_basis="synthetic test grant",review="cleared for package preparation",privacy="cleared"))
        self.out=self.root/"package"
        m.prepare(self.plan,self.src,self.out)
        self.item=json.loads((self.out/"proposed-registry.json").read_bytes())["items"][0]
        self.zip=self.out/self.item["filename"]

    def http(self,url,dest,limit):
        data = self.zip.read_bytes()
        if "/metadata/" in url:
            data=json.dumps({"metadata":{"identifier":self.item["identifier"]},"files":[dict(name=self.zip.name,source="original",size=str(self.zip.stat().st_size))]}).encode()
        dest.write_bytes(data)
        return dict(url=url,http_status=200,downloaded_bytes=len(data),body_sha256=m.sha(data))

    def test_original_readback(self):
        r=m.readback(self.item,self.root/"restore","mock only",self.http)
        self.assertEqual(r["status"],"published-verified")
        self.assertEqual(r["restoration"]["internal_checksums"],6)
        self.assertEqual(len(r["restoration"]["restored_members"]),7)

    def test_remote_mutation(self):
        def changed(url,dest,limit):
            r=self.http(url,dest,limit)
            if "/download/" in url:dest.write_bytes(dest.read_bytes()[:-1]+b"X")
            return r
        r=m.readback(self.item,self.root/"restore","fixture",changed)
        self.assertIn("SHA-256",r["failure"])
        self.assertFalse((self.root/"restore/restored").exists())

    def test_derivative_rejected(self):
        def derivative(url,dest,limit):
            r=self.http(url,dest,limit)
            dest.write_bytes(dest.read_bytes().replace(b'"original"',b'"derivative"'))
            return r
        r=m.readback(self.item,self.root/"restore","fixture",derivative)
        self.assertIn("listing mismatch",r["failure"])
        self.assertEqual(len(r["requests"]),1)

    def test_http_vs_dns(self):
        for i,status in enumerate((404,None)):
            r=m.readback(self.item,self.root/str(i),"fixture",lambda *args:{"http_status":status})
            self.assertEqual(r["status"],"unavailable-at-observation" if status else "published-verification-pending")

    def test_rebuild_same_bytes_and_no_automatic_approval(self):
        (self.src/"unlisted").write_text("private")
        out=self.root/"second"
        m.prepare(self.plan,self.src,out)
        self.assertEqual(self.zip.read_bytes(),(out/self.zip.name).read_bytes())
        self.assertEqual(json.loads((out/"request.json").read_bytes())["decision"],"pending")

    def test_unsafe_or_ambiguous_registry(self):
        for invalid in ("../x",".git/config","a/../b","AUX","/x","x\\file","ARCHIVE-002-QSOL-RESEARCH-RECOVERY.zip"):
            with self.subTest(invalid=invalid):
                self.assertFalse(m.safe(invalid))
        wrong=deepcopy(self.item)
        wrong["members"].append(wrong["members"][0])
        with self.assertRaises(ValueError):m.inventory(wrong)

    def test_unknown_rights_privacy_and_source_tamper(self):
        for key,value in (("applicable_terms","unknown"),("privacy","pending"),("sha256","0"*64)):
            wrong=deepcopy(self.plan);wrong["files"][0][key]=value
            with self.assertRaises(ValueError):m.prepare(wrong,self.src,self.root/"bad")

    def test_owner_record_requires_named_owner_and_real_date(self):
        record = dict(owner="Fixture reviewer", date="2026-12-01", decision="approve",
                      destination=self.item["item_url"], **{k:self.item[k] for k in ("bytes","filename","sha256")})
        m.validate_approval(record,self.item)
        for change in ({"owner":[]}, {"owner":True}, {"date":"pending"}, {"date":"2026-02-31"},
                       {"destination":"elsewhere"}, {"sha256":"0"*64}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                m.validate_approval({**record,**change},self.item)

    def test_padded_unknown_terms_fail_closed(self):
        wrong = deepcopy(self.plan)
        wrong["files"][0]["applicable_terms"] = "  Unknown "
        with self.assertRaisesRegex(ValueError,"Unresolved grant"):
            m.prepare(wrong,self.src,self.root/"bad")

    def test_coverage_against_independent_manifest(self):
        wrong=deepcopy(self.item)
        wrong["members"]=[r for r in wrong["members"] if r["path"]!="example.txt"]
        with self.assertRaises(ValueError):m.restore(wrong,self.zip,self.root/"wrong")
