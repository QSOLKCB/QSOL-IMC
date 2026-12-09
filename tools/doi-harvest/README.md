# ARCHIVE-003A — The Scholarly Archaeologist

Dependency-free Python 3.11+ collector for DataCite public metadata and activity history. Read-only GET; no credentials, browser automation, publisher downloads or account changes. The CLI refuses output paths inside the repository, including symlink-resolved paths. All private outputs belong outside the repository. No fresh network calls in CI.

## Local commands (run from repository root)

```bash
mkdir -p ~/QSOL-RECOVERY/datacite
uv run --no-project python tools/doi-harvest/harvest.py plan \
  --audit ~/QSOL-RECOVERY/academia/ARCHIVE-002B-ATTRIBUTION-AUDIT-CORRECTED.json \
  --output ~/QSOL-RECOVERY/datacite/lineage-plan.json

uv run --no-project python tools/doi-harvest/harvest.py collect \
  --plan ~/QSOL-RECOVERY/datacite/lineage-plan.json \
  --limit 10 --offset 0 \
  --output ~/QSOL-RECOVERY/datacite/lineage-batch-001

uv run --no-project python tools/doi-harvest/harvest.py replay \
  --input ~/QSOL-RECOVERY/datacite/lineage-batch-001 \
  --output ~/QSOL-RECOVERY/datacite/lineage-batch-001-replay.json
```

Use new output names for subsequent batches; increment the offset by the number of selected DOI targets, not by relationship count. Each target has a direct metadata lookup and an activity lookup. A 404 on metadata does not prevent the activities request; 429 stops the batch. Exit 2 indicates incomplete collection, including expected unavailable endpoints; inspect the receipt. Every saved body and header-list JSON has a SHA-256 receipt. Headers are a serialized header list, not verbatim HTTP wire bytes. Capture directory must not already exist. Interrupted captures without a final receipt are partial evidence, not replay-ready. Replay refuses altered bytes, wrong identities and invalid pagination; it never calls the network.

For a single DOI use collect --doi 10.5281/zenodo.24298148 --output NEW_DIRECTORY. For live creator search use discover --output NEW_DIRECTORY, then replay. Discovery uses cursor pagination with 100 records per page; activity pagination follows returned links and checks reported totals. Each invocation caps pages, response bytes and batch size. 5xx retries are bounded; 429 is not retried. A complete capture describes that endpoint's observed results, not the entirety of historical research.

The activity replay reports historical creator snapshots and state transitions, with a continuity flag; a missing creation event or gap cannot prove a complete history. Creator name and exact ORCID must occur on the same creator. A historical match is evidence for review, not automatic current authorship or rights. All version relationships remain contextual until independently checked at both endpoints. No manuscript admission or changes to the 40-record public projection are made. The existing Academic Standards and reconstruction review process remain mandatory.

## Admission checklist

The replay output includes a private review queue grouped by exact DOI, with current and historical matches, conflicts, unresolved identities and explicit non-admission flags. It also retains the collection selection and plan digest. Use it to review same-DOI creator snapshots, byline conflicts, concept/version links and source chronology. For new public records preserve stable IDs, exact author order, source pointers and review status; verify the projection against the source evidence. Historical activities are a new evidence class, not yet supported by the existing public admission validator. Do not manually relabel them as live registry evidence. For PDFs compare the printed byline and identifier, verify original bytes, check rights, coauthor roles and privacy, and obtain a human admission receipt. No automatic copying of ZIPs or PDFs.

## Tests

```bash
uv run --no-project python -m unittest discover -s tools/doi-harvest -p 'test_*.py' -v
bun scripts/validate-catalog.cjs
```

API documentation: https://support.datacite.org/docs/pagination ; https://support.datacite.org/docs/tracking-provenance ; https://support.datacite.org/docs/rate-limit .
