# Alexandria preservation

The public registry contains identifiers, whole-file fingerprints and the approved member manifests. The two initial entries reflect the owner's report of publication. The owner downloaded both original ZIPs. Both owner-workstation restorations and fresh local restorations match the approved file manifests. The registry retains the earlier DNS observation. Retrieval timestamps, HTTP headers and raw remote metadata were unavailable for the owner download. Second-host restoration remains pending. The private master, full source snapshot, private review queues and raw retrieval evidence stay outside the public tree. A public registry change requires review of a dated observation. A local transport failure leaves availability undetermined. A positive HTTP response alone cannot establish a verified deposit.

## Verify on a second host

Copy this tool and preservation/mirrors.json through an independent channel with the approved fingerprints. Choose new private output directories outside any web root. Use the release root as working directory. Record the actual host description, UTC time and verifier identity privately. Run the commands on the machine that performs the retrieval.

```bash
python3 tools/alexandria/mirrors.py readback ALEXANDRIA-001 /private/fresh-source --location "independent host description"
python3 tools/alexandria/mirrors.py readback ALEXANDRIA-002 /private/fresh-research --location "independent host description"
```

Each command reads the exact IA identifier and original file listing, retains raw metadata and separate request observations, checks the original ZIP length and SHA-256 before extraction, verifies safe paths and CRC, and reads back the fresh restored files against the independent manifest and complete internal checksum coverage. Receipts include actual HTTP status when a response exists, URLs, timestamps, observed counts and evidence location. Code 2 signifies incomplete read-back. Preserve any failed attempt and use a fresh directory for another observation. To verify a copy obtained independently from another mirror, run `verify ITEM_KEY ORIGINAL_ZIP NEW_DIRECTORY` and retain its JSON output together with destination and retrieval details.

## Prepare a reviewed edition

`prepare PLAN SOURCE_ROOT NEW_DIRECTORY` takes a JSON plan with fields `key`, `edition`, `metadata` and `files`. Choose a proposed identifier incorporating the edition, for example `qsol-imc-research-selection-2`. Metadata includes the identifier, title, creator, description, subjects (field `subject`), media type (`mediatype`) and rights. Every explicitly listed file requires the original relative path, bytes, SHA-256, provenance, applicable_terms, redistribution_basis, privacy value `cleared` and review value `cleared for package preparation`. Include the owner-reviewed README.md, CITATION.cff and all required notices and source forms. Rights and privacy evidence must have been checked by the reviewer before supplying a cleared row. The builder emits the ZIP, checksum and redistribution manifests, IA sidecar, proposed registry and a pending decision template. Inputs are read as bytes. Supply only public-safe text for the redistribution manifest.

For existing editions `verify ITEM ZIP NEW_RESTORED_DIR` and `repack ITEM RESTORED_DIR NEW_OUTPUT_DIR` re-create and verify the exact pinned ZIP with the recorded compression environment. The owner retains the approval document separately and enters decision, owner, date, destination, filename, bytes and SHA-256 for one exact edition. `inspect-approval ITEM ZIP OWNER_RECORD` validates those bindings and restores the local package. It does not authenticate a signature or grant rights. After any owner-performed transfer record the assigned identifier and a fresh destination-specific read-back. These commands implement no publishing API.

## Software Heritage source preservation

1. Identify the public Git origin, tag, peeled commit and tree. Review the whole public origin and history for suitability; the source-preservation service may visit reachable references beyond the selected tag. Private artifacts and package ZIPs belong outside that request.
2. After separate owner authorization, use Software Heritage **Save Code Now**, select Git and enter the public repository origin. Record the request/visit identifier and UTC time. If access is restricted, record that observation and defer.
3. Once the visit succeeds, open the archived origin and select the exact release revision. Copy its revision and directory SWHIDs and the full contextual permalink, including the origin and snapshot/visit context when available. Compare the browsed tree and selected file bytes to the release. Record the actual visit status and retrieval timestamp. A locally computed identifier alone cannot establish ingestion.
4. Distinguish a Git revision (`swh:1:rev:…`), directory (`swh:1:dir:…`) and a Software Heritage snapshot (`swh:1:snp:…`). Preserve the distinction between a lightweight Git tag and an annotated release object. Add a reviewed public mirror entry only with supporting evidence.

[Software Heritage guidance](https://www.softwareheritage.org/software-heritage-faq/) · [SWHID specification](https://www.swhid.org/specification/v1.2/) · [Internet Archive metadata read API](https://archive.org/developers/md-read.html)
