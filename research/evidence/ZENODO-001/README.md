# ZENODO-001 — DOI state-transition chronology

**QSOL-IMC — Research Sovereignty by Design**

Observed 9 December 2026. All times UTC. This is a bounded preservation observation, not an investigation of a named individual.

## Method

Eight known DOI identifiers were deliberately selected from several research programmes and a reference deposit. The owner queried DataCite's public DOI activities endpoint for each identifier, retaining JSON responses and HTTP headers locally. The supplied terminal transcript reports eight HTTP 200 responses and sixteen successful SHA-256 file checks. The extraction printed initial scalar state observations and later state-change pairs. The transcript, not the raw JSON or headers, is the input to this PR. The sixteen individual digest values were not supplied. The separate earlier one-DOI response and header hashes in observations.json are not hashes of this later batch.

## Results

| Metric | Observation |
| --- | ---: |
| Selected identifiers | 8 |
| HTTP 200 (reported) | 8 |
| Response/header checksum checks (reported) | 16 |
| Findable to Registered transitions | 8 |
| Distinct transition timestamps | 7 |
| First | 2026-12-01 09:13:24 UTC |
| Last | 2026-12-01 09:13:58 UTC |
| Elapsed | 34 seconds |

The exact times and identifiers are preserved in [transcript.txt](transcript.txt), [observations.json](observations.json) and the derived [timeline.csv](timeline.csv). The first four source fields and checksum status describe reported observations, not new independent network tests. The earlier single-DOI observation reported repository attribution to cern.zenodo; attribution is to a repository account, not a human or complainant.

## Claim boundary

The selected records exhibit tightly clustered identical DOI state transitions, consistent with coordinated execution across the sample. No estimate of account-wide coverage is justified by the deliberately selected sample. The timing does not establish the triggering reason, complainant identity, human versus automatic decision-making, whether individual assessments occurred beforehand, physical deletion of files, or scientific validity. Missing from public search is not synonymous with deleted. The recorded state changes are not themselves the repository's content-removal reasons. The metadata may remain recoverable through activities even where records are not Findable; this is not a guarantee of continuing access.

No personal-dispute descriptions, allegations, raw abstracts or private evidence are republished. The reference deposit title is deliberately withheld. This is a technical observation under the Academic Standards charter, not independent peer review or an editorial admission of the underlying publications.

## Reproduce a fresh observation (optional, read-only network requests)

Run from a separate local directory, not the public repository. The original collection was a first-page request for each DOI; future responses may differ or be paginated. Retain any existing originals without overwriting them.

```bash
mkdir -p ~/QSOL-RECOVERY/datacite
cd ~/QSOL-RECOVERY/datacite
workdir=$(mktemp -d withdrawal-study-replay.XXXXXXXX)
cd "$workdir"
for doi in 24298148 24097287 21494678 22831753 21308248 22108865 22026554 23876710; do
    curl --silent --show-error --max-time 60 \
      --dump-header "${doi}.headers" --output "${doi}.json" \
      --write-out "${doi}: HTTP %{http_code}\\n" \
      "https://api.datacite.org/dois/10.5281/zenodo.${doi}/activities" || exit 1
    sleep 1
done
sha256sum -- *.json *.headers > SHA256SUMS
sha256sum -c SHA256SUMS
```

The above captures the returned first page, including HTTP errors, not necessarily every activity. Check HTTP status, response identity and pagination metadata before making completeness claims. Keep raw API responses private until rights and privacy review; they may contain personal material. Do not replace the original observation with a later snapshot.

Official API documentation: https://support.datacite.org/docs/tracking-provenance and https://support.datacite.org/docs/how-do-i-detect-removed-records-or-retractions-with-the-rest-api.

## Offline archive verification

From repository root, run `bun scripts/validate-withdrawal.cjs` (or `node scripts/validate-withdrawal.cjs` for the existing CI lane). It verifies chronology, derived views and transcription consistency; it does not independently attest the owner-provided API evidence. The existing catalogue check invokes it. To regenerate the derived views, run `bun scripts/render-withdrawal.cjs`.
