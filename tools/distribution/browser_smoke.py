# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Exercise a restored package in Chromium over loopback and offline file URLs."""
import argparse
from functools import partial
import hashlib
import html
import http.server
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading


def harness(entry, citation_hash):
    return """<!doctype html><meta charset="utf-8"><output id="result">pending</output>
<iframe id="site"></iframe><script>
const frame = document.getElementById('site'), result = document.getElementById('result');
function check(condition, message) { if (!condition) throw Error(message); }
async function test() {
  const doc = frame.contentDocument;
  const search = doc.getElementById('library-query'), programme = doc.getElementById('library-programme');
  try {
    await frame.contentWindow.fetch('./unexpected-request');
    throw Error('site policy allowed runtime fetch');
  } catch (error) {
    check(error.name === 'TypeError', 'runtime network isolation');
  }
  const count = () => doc.getElementById('library-count').textContent;
  const input = (s) => { search.value = s; search.dispatchEvent(new Event('input')); };
  check(count() === '39 family groups · 40 DOI identities', 'initial count');
  input('21494678');
  check(doc.querySelectorAll('[data-family]:not([hidden])').length === 1, 'DOI filter');
  input('no-such-citation-001');
  check(count().startsWith('0 family groups'), 'empty results');
  input(''); programme.value = 'qec'; programme.dispatchEvent(new Event('change'));
  check(count().endsWith('7 DOI identities'), 'programme filter');
  const citations = doc.querySelector('a[download="citations.csl.json"]');
  const response = await fetch(citations.href);
  const bytes = await response.arrayBuffer();
  const actual = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)),
                            n => n.toString(16).padStart(2,'0')).join('');
  check(actual === CITATION_HASH, 'citation download');
  check(JSON.parse(new TextDecoder().decode(bytes)).length === 40, 'citation count');
  const local = doc.querySelector('[data-family]:not([hidden]) a');
  const title = local.textContent;
  await new Promise(resolve => { frame.onload = resolve; local.click(); });
  check(frame.contentDocument.querySelector('h1').textContent === title, 'record navigation');
  await new Promise(resolve => { frame.onload = resolve; frame.contentDocument.querySelector('nav a').click(); });
  check(frame.contentDocument.getElementById('library-count').textContent ===
        '39 family groups · 40 DOI identities', 'return navigation');
  result.textContent = 'PASS';
}
frame.onload = () => test().catch(e => { result.textContent = e.message; });
frame.src = ENTRY;
</script>""".replace('ENTRY', json.dumps(entry)).replace('CITATION_HASH', json.dumps(citation_hash))


def run(site, chromium):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)/'host'
        shutil.copytree(site, root)
        sub = root/'nested'/'archive'
        shutil.copytree(site, sub)
        sha = hashlib.sha256((site/'research/library/citations.csl.json').read_bytes()).hexdigest()
        requests = []
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, fmt, *args):
                requests.append(fmt % args)
        with http.server.ThreadingHTTPServer(('127.0.0.1',0), partial(Handler,directory=root)) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            origin = f'http://127.0.0.1:{server.server_port}'
            results = []
            try:
                for label,entry,offline in [('root','./index.html',False),
                                            ('subpath','./nested/archive/index.html',False),
                                            ('offline','./nested/archive/index.html',True)]:
                    probe = root/'probe.html'
                    probe.write_text(harness(entry, sha))
                    before = len(requests)
                    cmd = [chromium, '--headless', '--disable-gpu', '--disable-background-networking',
                           '--no-first-run', '--disable-extensions', '--disable-sync', '--disable-component-update',
                           '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
                           '--allow-file-access-from-files', f'--user-data-dir={temp}/profile-{label}',
                           '--virtual-time-budget=12000','--dump-dom',
                           probe.as_uri() if offline else origin+'/probe.html']
                    result = subprocess.run(cmd,capture_output=True,text=True,timeout=40)
                    status = re.search('<output id="result">([^<]*)</output>', result.stdout)
                    if result.returncode or not status or html.unescape(status.group(1)) != 'PASS':
                        raise ValueError(f'{label} browser check failed, exit={result.returncode}, '
                                         f'probe={status.group(1) if status else "absent"}: {result.stderr[-800:]}')
                    if offline and len(requests) != before:
                        raise ValueError('file restore made an HTTP request to the test server')
                    results.append(dict(mode=label, result='PASS', loopback_requests=len(requests)-before))
            finally:
                server.shutdown()
                thread.join()
        return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site',type=Path)
    parser.add_argument('--chromium',default='google-chrome')
    args = parser.parse_args()
    print(json.dumps(run(args.site,args.chromium),indent=2))
