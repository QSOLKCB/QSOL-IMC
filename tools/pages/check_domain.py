# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Observe the apex HTTPS route and a stable deep link using the system trust store."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

ORIGIN = 'https://qsol-imc.com'
PROBES = [('/', b'QSOL-IMC'), ('/research/publications/qsol-r0034/', b'ETQ-303')]


def probe(pair):
    path, marker = pair
    url = ORIGIN + path
    try:
        with urlopen(url,timeout=12) as response:
            final = urlsplit(response.geturl())
            good = (response.status == 200 and final.scheme == 'https' and final.netloc == 'qsol-imc.com'
                    and final.path in (path,path+'index.html') and marker in response.read(1024*1024))
            return dict(url=url,status=response.status,final_url=response.geturl(),qualified=good)
    except (HTTPError,URLError,OSError) as error:
        return dict(url=url,status=getattr(error,'code',None),error=str(error),qualified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observe',action='store_true',help='report an observation without gating the offline build')
    args = parser.parse_args()
    with ThreadPoolExecutor(2) as pool:
        checks = list(pool.map(probe,PROBES))
    qualified = all(row['qualified'] for row in checks)
    print(json.dumps(dict(observed_utc=datetime.now(timezone.utc).isoformat(),qualified=qualified,checks=checks),indent=2))
    raise SystemExit(0 if qualified or args.observe else 1)
