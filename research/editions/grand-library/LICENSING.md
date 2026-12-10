# Licensing and attribution

**QSOL-IMC — Research Sovereignty by Design**

## Original archive infrastructure

The original QSOL-IMC website infrastructure, scripts, tests, build workflows and original interface assets are distributed under the existing [Mozilla Public License 2.0](LICENSE). The source notice for QSOL-IMC's own infrastructure contributions is:

```text
SPDX-License-Identifier: MPL-2.0
Copyright (c) 2026 Trent Slade / QSOL-IMC
```

Use the appropriate comment syntax for the language, preserving shebangs and document declarations. Generated HTML carries the same notice through its generator and expressly limits the notice to archive infrastructure; embedded research content and metadata retain their own rights. Additional accurate contributor notices must be retained. Do not substitute QSOL-IMC's notice for another contributor's notice.

MPL 2.0 section 3.4 requires preservation of the substance of applicable notices in covered source, except to correct known factual inaccuracies. The licence permits modification, redistribution and commercial use subject to its terms, including the source-form requirements for distributed covered files. It does not impose a new visible branding, endorsement or citation condition. This document describes scope and maintenance practice; it does not amend the MPL.

## Research content and preserved materials

- Original manuscripts, datasets, source snapshots and other research artifacts retain their applicable original licences and attribution. A licence for the archive code does not grant rights over those materials.
- The preserved originals in `research/artifacts/` (apart from the archive-generated navigation page) must remain byte-identical, with their original licence files and custody receipts. No blanket relicensing or new copyright claim is made over them.
- Bibliographic metadata, original abstracts, evidence transcripts, citations, DOI observations and related external works remain separate from infrastructure licensing. Respect their provenance, applicable rights and existing notices. The archive's attribution gate does not establish copyright ownership.
- New original manuscripts and datasets require the existing Academic Standards admission and redistribution review. Third-party software and assets must be reviewed for licence compatibility and credited before inclusion. Keep their notices; do not stamp them with the QSOL-IMC ownership notice.
- Scholarly citation is requested as good academic practice. Cite the actual authors, work, DOI or persistent archive identity and relevant version; do not mistake a code licence for ownership of mathematical ideas or a guarantee of scientific validity.

## Maintenance gate

The scoped first-party infrastructure files are checked by `bun scripts/validate-licensing.cjs` and the existing catalogue CI. New first-party files in the covered locations must include an appropriate notice. Any future third-party inclusion or non-first-party exception requires explicit scope review, preservation of the original notices and an appropriate adjustment to the validator; passing a check does not establish legal ownership. The HTML template output remains subject to deterministic rendering checks. JSON, CSV, plain-text evidence and research documents are not modified to add comments.

The repository's existing LICENSE remains the authoritative licence text. See the [official MPL text](https://www.mozilla.org/en-US/MPL/2.0/) and [Mozilla FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) for further guidance.
