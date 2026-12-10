# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Exercise the emitted library offline in an installed Chromium browser via --dump-dom."""
import argparse
import html.parser
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


class Counts(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.result = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if fields.get("id") == "browser-receipt":
            self.result = json.loads(fields["data-results"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default="google-chrome")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        lib = work / "research/library"
        lib.mkdir(parents=True)
        for name in ["search.js", "citations.csl.json", "citations.bib"]:
            shutil.copyfile(ROOT / "research/library" / name, lib / name)
        shutil.copyfile(ROOT / "styles.css", work / "styles.css")
        page = (ROOT / "research/library/index.html").read_text()
        # All document sources are local files. Only the added deterministic test driver is inline.
        policy = '<meta http-equiv="Content-Security-Policy" content="default-src file:; script-src file: \'unsafe-inline\'; style-src file: \'unsafe-inline\'; connect-src \'none\'">'
        page = page.replace("<head>", "<head>" + policy, 1)
        seed = json.loads((ROOT / "research/publications/records.json").read_bytes())["records"]
        families = json.loads((ROOT / "research/library/families.json").read_bytes())
        by_id = {r["id"]: r for r in seed}
        first = seed[0]
        sample_type = next(r["resource_type"] for r in seed if r["resource_type"])
        sample_version = next(r["version"] for r in seed if r["version"])
        programme = families["programmes"][0]
        tests = [
            ("orcid", "0009-0002-4515-9237", "", len(seed)),
            ("normalized-creator", "sLaDe,   tReNt", "", len(seed)),
            ("doi", first["doi"], "", None),
            ("title", first["title"], "", None),
            ("date", first["publication_date"], "", None),
            ("type", sample_type, "", None),
            ("version", sample_version, "", None),
            ("programme-name", programme["title"], "", len(programme["members"])),
            ("programme-filter", "", programme["id"], len(programme["members"])),
            ("absent", "unindexed-query-8893", "", 0),
        ]
        # A family carries all its members when one matches. Check the queried identity below.
        example_ids = {
            "doi": first["id"], "title": first["id"], "date": first["id"],
            "type": next(r["id"] for r in seed if r["resource_type"] == sample_type),
            "version": next(r["id"] for r in seed if r["version"] == sample_version),
        }
        driver = """
<script>addEventListener("DOMContentLoaded", () => {
 const q=document.querySelector("#library-query"),p=document.querySelector("#library-programme"),rows={};
 for (const [test,value,group] of TESTS) {
  q.value=value;p.value=group;q.dispatchEvent(new Event("input"));p.dispatchEvent(new Event("change"));
  const visible=[...document.querySelectorAll("[data-family]")].filter(e=>!e.hidden);
  rows[test]={count:visible.reduce((n,e)=>n+Number(e.dataset.size),0),families:visible.map(e=>e.id)};
 }
 rows.exports=[...document.querySelectorAll("a[download]")].map(a=>a.getAttribute("href")).sort();
 const receipt=document.createElement("output");receipt.id="browser-receipt";receipt.dataset.results=JSON.stringify(rows);
 document.body.append(receipt);
});</script>""".replace("TESTS", json.dumps(tests))
        (lib / "index.html").write_text(page.replace("</body>", driver + "</body>", 1))
        result = subprocess.run(
            [args.browser, "--headless", "--disable-background-networking", "--disable-gpu",
             "--disable-dev-shm-usage", "--user-data-dir=" + str(work / "profile"),
             "--dump-dom", (lib / "index.html").as_uri()],
            capture_output=True, text=True, timeout=40)
        if result.returncode:
            raise RuntimeError(f"Chromium exited {result.returncode}: {result.stderr[-1200:]}")
        counts = Counts()
        counts.feed(result.stdout)
        if counts.result is None:
            raise ValueError("missing Chromium DOM test receipt")
        for key, _, _, expected in tests:
            got = counts.result[key]
            if expected is not None and got["count"] != expected:
                raise ValueError("wrong count for " + key)
            if key in example_ids:
                family = next(f for f in families["families"] if example_ids[key] in f["members"])
                if family["id"] not in got["families"]:
                    raise ValueError("missing identity for " + key)
        if counts.result["exports"] != ["citations.bib", "citations.csl.json"]:
            raise ValueError("missing citation download")
        print(json.dumps({"result": "pass", "transport": "file", "connect_src": "none",
                          "queries": len(tests), "download_links": 2, "baseline_records": len(by_id)}))


if __name__ == "__main__":
    main()
