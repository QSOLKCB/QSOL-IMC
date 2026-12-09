# ARCHIVE-002B — The Reconstruction

QSOL-IMC — Research Sovereignty by Design.

## Attribution gate

The supplied 5.11 MB inventory has been audited offline. The public receipt records the exact inventory and private audit SHA-256. Each of its 1,142 DOI identities was examined for a direct same-DOI creator observation from DataCite, Crossref or Zenodo. An exact creator ORCID and matching creator name are required; a matching title, organization, related DOI or ORCID self listing alone is insufficient. Creator order is preserved. Conflicting registry or printed bylines are held. Matching metadata is association evidence, not proof of legal ownership or independent authorship authentication.

The 36 unidentified candidates and 123 original local identities remain in the private audit; the original 123 public historical recovery candidates are unchanged and are not certified. Of 563 matching records, this PR selects 40 as metadata-review candidates (31 existing IDs and 9 new IDs reserved at qsol-r0124–qsol-r0132). The remaining 523 exact matches require selection and editorial review. The public subset keeps the two ETQ identifiers distinct and records their declared HasVersion link. The private audit retains all 528 relationship observations without propagating attribution along edges. Additional relation data in the original ZIP has not been inspected.

## Local replay (keep inputs and outputs outside this repository)

```bash
bun scripts/audit-reconstruction.cjs ~/QSOL-RECOVERY/academia/ARCHIVE-002-INVENTORY.json ~/QSOL-RECOVERY/academia/ARCHIVE-002B-ATTRIBUTION-AUDIT.json
bun scripts/validate-reconstruction.cjs
```

The audit refuses to overwrite an output. Review exact creator matches, conflicts, titles, contributor roles and rights against original source metadata before adding more records. The full inventory and private audit are not deployed; the ZIP receipt is producer-reported, not independent rehashing of archive members. Existing policy requires human editorial review and a scoped admission receipt for original manuscripts; all 165 recovered originals require redistribution review. No ZIP, manuscript or private evidence was copied to this public branch. Large source ZIPs remain outside Git and Pages.

To add metadata, allocate a stable ID without reusing or changing any old ID, select only rows with registry-orcid-match and no hold from the private audit, preserve the exact captured creator byline and provenance, and update the public projection and receipt counts. Run `bun scripts/render-publications.cjs` and `bun scripts/validate-catalog.cjs`. CI validates public structure and synthetic negative controls; without the private input it cannot independently replay the full attribution audit. The current seed is manually selected and transcribed from that audit. No approval is inferred from passing validation.

Run `bun scripts/verify-reconstruction-source.cjs /path/to/ARCHIVE-002-INVENTORY.json` before merging any projection against this snapshot. This rechecks the full private audit digest and each selected DOI, title, ordered byline, source pointer, date, version, creator ORCID and index, and each published version edge. The historical candidate with a detected registry byline conflict is explicitly flagged in the legacy index and its direct DOI link disabled; its original identifier and observations remain. A previously reported PDF byline conflict for DOI 10.5281/zenodo.17848728 was corrected on replay: the PDF observation does not identify a DOI, so it cannot establish a same-DOI byline conflict. Its captured registry metadata passes the creator gate, but the manuscript's attribution remains unresolved and the record is not added to the public seed. The corrected audit has 563 matches and one conflict; the original inventory digest and all 40 public seed records are unchanged.
