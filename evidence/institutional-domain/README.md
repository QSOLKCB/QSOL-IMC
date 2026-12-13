# Institutional HTTPS qualification

The repository checker returned HTTP 200 with the expected QSOL-IMC home and ETQ-303 content at both institutional HTTPS routes. Python's default certificate trust and hostname verification were enabled.

The prior hosted observation is preserved verbatim in `hosted-https.log`: GitHub Actions run 48558910616, public-stage job 149195993854, source commit 281b19251e5fec3b9d0e22d212f65071964b7c8f, observed 2026-12-10T13:41:37.333178+00:00. The migration PR's hosted public-stage job repeats this check before qualification.

`local-https.json` records the current local observation. This environment uses a trusted HTTPS inspection proxy; that result alone is not independent evidence of the origin certificate. The GitHub-hosted checker provides the origin qualification. No certificate-verification bypass is used.

The current stage uses https://qsol-imc.com/ for canonical pages, scholarly metadata, machine catalogue, sitemap and institutional links. The GitHub Pages alias remains documented, and browser qualification covers HTTP root, repository subpath and offline file navigation.

`build.json` records the new portable build and frozen-edition comparison. The local browser launch could not run because the installed Chromium launcher has no browser binary; browser qualification runs in hosted CI.

No existing Alexandria package, metadata, verification receipt, licence, attribution or original research payload is modified. The exact ARCHIVE-006 candidate is reproduced from its pinned source and compared to its existing receipt. The new portable build has its own fingerprint and does not replace the v2.0.0 release or any frozen edition. DNS and Pages configuration are unchanged; deployment remains automatic after Trent merges a qualified PR.
