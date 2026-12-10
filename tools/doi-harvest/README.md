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

Use new output names for subsequent batches; increment the offset by the number of selected DOI targets, not by relationship count. Each target has a direct metadata lookup and an activity lookup. A 404 on metadata does not prevent the activities request; 429 stops the batch. Exit 2 indicates incomplete collection, including expected unavailable endpoints; inspect the receipt. Every saved body and header-list JSON has a SHA-256 receipt. Headers are a serialized header list, not verbatim HTTP wire bytes. Capture directory must not already exist. New captures checkpoint the receipt after every endpoint. Existing legacy captures without a receipt require a new bounded capture. Replay refuses altered bytes, wrong identities and invalid pagination; it never calls the network.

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

## Resume and reconcile private batches

Each capture writes an atomic `receipt.json` initially and after each completed endpoint. A process interrupted during pagination can resume the last incomplete endpoint from its first page. Pass earlier capture directories to a new output directory. Each repeated `--resume-from PATH` verifies the earlier receipt and response hashes. Completed endpoints and observed 404/410 endpoints are skipped during that investigation. A fresh survey without resume revisits those observations. A 429 ends the invocation. Review its headers and observe the waiting period before any manual resume. Preserve every capture, including partial attempts. New batch and reconciliation outputs require unused paths outside the checkout.

```bash
python3 tools/doi-harvest/harvest.py collect --plan "$private/plan.json" --offset 0 --limit 10 --max-pages 20 --resume-from "$private/batch-1" --output "$private/batch-2"
python3 tools/doi-harvest/harvest.py reconcile --input "$private/batch-1" --input "$private/batch-2" --output "$private/reconciled.json"
```

The public unauthenticated collector spaces requests by at least one second; HTTP server-error retries are bounded. Run one collector per IP and account for other clients sharing its rate allowance. Retain timestamps, return statuses, response bytes, headers and their hashes. Transport failures carry the affected URL and error. A ten-target pilot with verified live response bytes is required before a larger campaign run. [DataCite request limits](https://support.datacite.org/docs/rate-limit)

Reconciliation replays each batch offline. Repeated copies of the same capture or event are deduplicated, with source references retained. Competing observations at a version or conflicting event identities require review. Current registry rows are observations at retrieval time. Historical snapshots distinguish explicit after-values from unchanged values carried across contiguous versions. A version gap clears both creator and relationship state. An explicit later change supports its own after-state without filling the gap. Version relationships are directional and carry no attribution.

The reviewed activity test fixture is a field projection of a historical DataCite response for the publicly catalogued ETQ-303 v3.0.1 deposit. It preserves the recorded create/update shapes, `related_identifiers` spelling, creator form, pagination metadata and dates. Activity IDs and the related target DOI are test aliases. Affiliation, unrelated changes and account fields were omitted. Full historical responses remain private.

For prior individual DataCite activity response bodies with known provenance, pass `--archived-activity DOI FILE SHA256` to `reconcile` for each response. The expected hash comes from the independently retained capture ledger. The importer binds each event to its DOI and body, checks the unique event count against the reported total, and labels a truncated page as partial. Archived activity rows enter only the historical layer.

A captured HTTP 200 still requires a correctly scoped, replayable resource. The collector and archival importer check the next endpoint even when a page bound prevents following it. Malformed activity envelopes retain their raw network response and yield a failed endpoint observation. The private direct-record projection preserves ordered contributors and their roles, source date precision, version, resource types, state and rights fields when the response supplies them.

### Resuming the ten-target qualification

Start with offset 0, limit 10 and 20 pages per endpoint in the reviewed private plan. Supply one `--resume-from` for each previous capture directory, including interrupted runs that have a receipt. A new empty output path retains the previous observations. Replay verifies body lengths and hashes, the recorded page and retry bounds, counts and endpoint chains. A DNS error supplies no HTTP observation. HTTP 429 stops collection. Review the actual direct record and activity envelopes and the offline reconciliation before selecting the next offset. Registry and historical evidence describe the state at their respective observation times.

### Interpreting a direct lookup without metadata

Every replayed job records an `endpoint_disposition`. A complete representation passed identity, body, count and pagination checks. An observed absence requires an HTTP 404 or 410 and a matching DataCite JSON:API error body. The capture retains the HTTP status, byte counts and hashes. The representation stays incomplete and supplies no current creator. Other incomplete or malformed outcomes remain unresolved. Resume reuses complete representations and recognized absences. A missing activity representation cannot support a complete history.

A bounded investigation can finish with direct metadata unavailable. Verify each expected DOI and endpoint, the direct endpoint's actual disposition, the completeness of the returned activity pages and the creator evidence separately. `collect` retains exit code 2 for a missing representation. Use `collect --endpoint activities` with a pinned plan when the direct observations are already in custody. Retain each earlier direct source URL, timestamp, HTTP status and fingerprint. This collection produces dated activity observations and carries no direct-lookup refresh. A 429 stops collection.

The fixture `fixtures/direct-404-reviewed.json` preserves a generic DataCite error document. Its only fields are the service status and public error title.
