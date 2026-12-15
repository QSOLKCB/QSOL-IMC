# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""One-time import with Pandoc 3.1.11.1. The offline Pages build uses the checked-in result."""
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


class Fragment(HTMLParser):
    """Keep document formatting and visible text. Never copy raw attributes or active embeds."""
    tags = set('h1 h2 h3 h4 h5 h6 p div blockquote pre code em strong del sub sup ul ol li '
               'dl dt dd table caption thead tbody tfoot tr th td br hr'.split())

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in self.tags:
            self.parts.append('<' + tag + '>')
        elif tag == 'img':
            self.parts.append(escape(dict(attrs).get('alt') or ''))

    def handle_endtag(self, tag):
        if tag in self.tags:
            self.parts.append('</' + tag + '>')

    def handle_data(self, text):
        self.parts.append(escape(text, quote=False))


def convert(source):
    html = subprocess.check_output([
        'pandoc', '--sandbox', '-f', 'gfm-raw_html', '-t', 'html5', '--wrap=none',
        '--shift-heading-level-by=1', '--no-highlight'], input=source)
    reader = Fragment()
    reader.feed(html.decode())
    reader.close()
    return ''.join(reader.parts)


if __name__ == '__main__':
    data = {}
    for path in sorted((ROOT / 'research/recovery/files').glob('*.md')):
        src = path.read_bytes()
        data[sha256(src).hexdigest()] = convert(src)
    Path(__file__).with_name('recovery-markdown.json').write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
