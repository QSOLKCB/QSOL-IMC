# Private manuscript review

Run `vault.py build --help` for arguments. Supply the sealed manuscript queue, the original inventory, and their trusted SHA-256 values. Use a new private output directory outside Git. To mark occurrences in a previously published edition, supply its original ZIP and the pinned occurrence admission ledger and both digests. Inclusion is bound to source path, original ID and bytes. The caller supplies the publication attestation. The tool performs no network access.

Open the resulting index.html locally. The index groups exact-byte copies and retains separate occurrence IDs, byline and role observations, original source, recorded dates and versions, explicit DOI locations, licence evidence, privacy checks and conflicting claims. The build prints the digest of index.json. The static HTML is for private inspection only.

For an Internet Archive read-back, use the downloaded original ZIP as the package input. The builder reads its item identifier from `IA-METADATA.json` and compares it to the sealed edition ledger. It reconciles each manifested original's bytes, digest and member path with one ledger ID and the same source location in the private queue. Record retrieval and restoration separately using the mirror verifier. A second copy with identical bytes retains its own occurrence ID and review disposition.

An owner can explicitly record a private decision using the following command with actual values. The data files and receipts belong outside Git and the public site.

```bash
python3 tools/manuscript-vault/vault.py decide --index /private/desk/index.json \
  --index-sha256 EXPECTED_INDEX_DIGEST --sha256 EXACT_CONTENT_DIGEST \
  --occurrence ORIGINAL_OCCURRENCE_ID --decision defer --owner REVIEWER \
  --reason "State the specific unresolved evidence" --receipts /private/decisions
```

For approval select `approve` and supply `--scope` describing the intended edition and distribution conditions. The version-one adapter recognizes the preflight's explicit, file-scoped CC BY 4.0 and MPL-2.0 grants with completed privacy review. Unrecognized evidence requires a separately reviewed queue revision. Record the new evidence and digest, rebuild and select the occurrence again. A receipt contains the index, occurrence evidence and original-file hashes. The named owner is a local attestation. Decisions have no automatic publication effect. Eligibility in this interface does not authorize transferring other occurrences, third-party content or private evidence.

## Subsequent artifact-specific reviews

For a new scope or another established grant, supply `--reviews` and `--reviews-sha256` from the private reviewer. The JSON object contains a `reviews` array. Each sheet binds `artifact_sha256` and `occurrence_id` and specifies reviewer, date, distribution_scope, ordered_byline, byline_evidence, licence, grant_locator, licence_obligations, privacy_evidence, third_party_evidence and conflict_disposition. A positive sheet must explicitly set identity_status to verified, rights_status to established, and privacy_status and third_party_status to cleared. The reviewer must resolve each flagged discrepancy against actual evidence before attesting. A new incomplete or adverse sheet holds its occurrence. Keep all prior sheets by digest. The decision command accepts an approval only for the scope printed in the index.

Start a small review batch with the exact source occurrence, original SHA-256, unchanged filename, printed byline, version and licence locator for each proposal. Distinguish references in a bibliography from an explicit DOI for the manuscript itself. Record the status of embedded content, permissions and privacy for the nominated distribution scope. Where images, third-party quotations or version-specific rights need evidence, record the unresolved question and defer the decision. The owner can consider each occurrence separately once its review is complete.
