# Research monorepo

QSOL-IMC — Research Sovereignty by Design.

- `records.json`: stable local record IDs, source observations and distinct publication, availability, editorial and custody fields.
- `index.html`: deterministic static view of the registry; offline search requires no network.
- `artifacts/`: source-pinned documents and provenance manifests, separate from original publication custody.

The first recovery includes the 86 ORCID groups from an owner-provided transcript, original public catalogue references, selective historical scholarly metadata and Academia discovery candidates. The raw ORCID export remains with the owner. No private context file, library identifier or personal correspondence is included. Four identifiers are held for editorial review without titles; two reserved identifiers are not declared published. Different identifiers are not conflated. Conflicting labels are retained as source observations; identical titles alone do not prove identity. Unidentified listings are discovery candidates, not distinct confirmed works. Preserve author order and contributor attribution when originals are obtained; no author claims are inferred from listing labels.

## Local workflow

From repository root:

```sh
bun scripts/render-research.cjs
bun scripts/validate-catalog.cjs
uv run --no-project python -m http.server 8000
```

Existing CI invokes the same checks via Node until a separately verified Bun migration. No runtime dependencies or network calls are required for browsing. External links are optional. New record IDs are append-only; do not recycle them. Before admitting manuscripts, inspect rights, attribution and privacy; record immutable source identity, original bytes, checksum and license. Do not rewrite historical documents or treat source documentation as a recovered publisher deposit. No personal-dispute material belongs in the public scientific library.

New admissions and material changes follow [Academic Standards](../ACADEMIC_STANDARDS.md). Complete a scoped [review receipt](../standards/review-template.json) for human editorial review; do not treat automated readiness as publication approval.

[Reconstructed bibliography](publications/) is a separate, attribution-screened subset of recovery candidates. Existing recovery records are not an authorship-certified bibliography. See [reconstruction methods](publications/README.md).

## Dated computational research deposits

- [IDENTITY-001 — The Identity Boundaries](evidence/IDENTITY-001/README.md) (2026-12-13): INV-007, INV-008 and INV-009 with exact source snapshot, evidence and editorial receipt. Repository custody pending separate public-stage admission.

- [ALEXANDRIA-004 — ETQ-303 archival recovery](evidence/ALEXANDRIA-004/README.md) (2026-12-13): [new Figshare DOI](https://doi.org/10.6084/m9.figshare.35307301.v1) and [original deposit preservation mirror](https://archive.org/details/qsol-imc-etq-303-v3.0.1); seven verified local original-file fingerprints, separate public-stage admission pending.

- [SOFTWARE-001 — Software DOI reconciliation](evidence/SOFTWARE-001/README.md) (2026-12-13): GALAXY, GLUBALL and OPT reuse their existing admitted historical records; NEXUS version-specific DOI remains a separate recovery candidate pending registry attribution and public accession review.
