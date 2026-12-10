# ARCHIVE-003 — The Living Library

The public library groups the existing 40 metadata candidates into 11 editorial programmes/topics and 39 evidence-defined family groups. A family is a connected component of explicit HasVersion/IsVersionOf observations between directly attributed DOI identities. Identical titles never create a family; singletons are unresolved, not proof of separate works. Publication IDs and bylines remain unchanged. Family anchors derive from the smallest member record ID in the current component, so a future merge may change a family anchor but not a publication ID. Programme assignments are editorial and do not prove version equivalence.

The corrected private audit contains 563 eligible identities and 528 declared version observations: one non-self link between eligible identities, 519 context-only edges, two self-references and six edges from ineligible sources. The private index preserves all observations and 562 components without transferring attribution. The other 523 matching identities remain outside the public library pending editorial selection. No manuscripts or private audit bytes are added.

## Reproduce locally

```bash
bun scripts/index-private-families.cjs \
  ~/QSOL-RECOVERY/academia/ARCHIVE-002B-ATTRIBUTION-AUDIT-CORRECTED.json \
  ~/QSOL-RECOVERY/academia/ARCHIVE-003-PRIVATE-FAMILIES.json
bun scripts/render-library.cjs
bun scripts/validate-catalog.cjs
```

The private command checks the original audit SHA-256 and refuses to overwrite an output. Keep private outputs outside Git. CSL-JSON and text citations preserve exact DOI and ordered registered byline; CSL resource types are format mappings. Search works offline, with the complete page readable without JS. The validator runs the real search script on a DOM fixture, not a real browser. Browser and owner acceptance remain outstanding. For future admissions, first follow the reconstruction procedure, update the programme manifest, regenerate and validate. Do not publish relationship-only records as authorship evidence.

## ARCHIVE-004B metadata admissions

From this release checkout, generate a fresh **private** proposal using the extracted, sealed recovery root. All commands run offline. Supply an absolute destination whose parent exists outside a Git worktree.

```bash
bun scripts/library-admission.cjs propose "$RECOVERY_ROOT" "$NEW_REVIEW" baseline
sha256sum "$NEW_REVIEW/ADMISSION-MANIFEST.json" "$NEW_REVIEW/preview/research/publications/records.json"
```

The manifest binds the source inventory, native audit, public seed, programme map, reservation ledger, ordered records, source pointers, snapshot SHA-256 and version edges. Review `ADMISSION-MANIFEST.json` alongside `preview/research/library/index.html`. The preview includes editable-source citation downloads; its output directory is private. Keep the manifest, ledger and decision receipts outside Pages. Absolute dates and publication states describe the recorded observations. Search accepts title, creator, contributor, ORCID, DOI, programme, resource type, date and version. A matching family shows its member identifiers together.

The proposal requires matching name and ORCID at the same creator position of the exact DOI, unchanged source bytes and a clear native audit disposition. Existing names, order and roles come from the verified source pointer. The gate refuses ambiguous multiple observations pending review. Source contributor roles and identifiers are retained separately from the creator byline. Historical activities, manuscript bylines and project declarations stay in the archaeological queue. A public metadata identity and private custody of an artifact are separate fields. Graph edges retain their direction between individually qualified endpoints.

The original public and historical ID spaces reserve all existing identifiers, including holds and DOI-less entries. Proposals allocate new identifiers in sorted DOI order above the recorded high-water mark. Keep `ID-RESERVATIONS.json` across revisions and pass its path in place of `baseline` when regenerating a proposal. `baseline` boots only the fixed ARCHIVE-002 inventory. A retained DOI keeps its prior ID; an ID remains reserved even if its old DOI falls outside the selected edition.

Existing programme assignments take precedence. An unambiguous inventory collection can supply an editorial grouping for a new candidate. Records with missing or multiple source collections await programme classification in a visible review category. Every identity has exactly one navigation assignment and retains all captured collection suggestions in the review manifest.

After the owner expressly approves the **exact metadata projection**, a separately delivered owner decision document may be used to stage a metadata overlay in a fresh private directory:

```bash
bun scripts/library-admission.cjs stage "$RECOVERY_ROOT" "$NEW_APPROVED_STAGE" \
  "$NEW_REVIEW/ID-RESERVATIONS.json" "$OWNER_DECISION"
```

The owner document requires schema `qsol.library.owner-decision.v1`, decision `approve-metadata-projection`, owner `Trent Slade`, a UTC ISO `decided_at`, `admission_manifest_sha256` matching the independently regenerated admission manifest, and `projection_sha256` matching the exact emitted publication records JSON. Custody of the decision and verification of its human origin belong to the reviewer. This command performs no deployment. Review the staged metadata in a separate admission PR before updating the public seed and its release receipts. A package approval or an archaeological evidence finding cannot supply this decision.

Run `bun scripts/validate-catalog.cjs` for the core local checks. Optional independent format validation uses `python3 tools/library/test_citations.py research/publications/records.json research/library` with Biber installed. The Chromium regression command is `python3 tools/library/test_browser.py --browser google-chrome`. It renders the local static page in a fresh profile with outbound document connections disabled and records ten search/filter cases and both citation links.

### Controlled integration review

Compare each proposed row with its DOI-specific registry capture, including the original creator sequence, contributor roles, publication date, resource type and version. The recovery inventory omits the resource type of the captured Zenodo entry for `10.5281/zenodo.21494678`. The new proposal uses the registered type “Software” and retains the existing record ID. Conflicting nonempty inventory and capture fields halt generation.

The public projection names the registry and the evidence class. Filesystem paths, JSON pointers, private record locators and custody information stay in the private admission manifest. Each version of the proposal requires a new decision naming both its manifest and public records SHA-256. Previously reviewed bytes and decision receipts remain evidence for their own editions only. A decision on a bibliographic edition confers no manuscript redistribution authority.

The proposed overlay is a private review output. Before a separate publication PR, regenerate and verify the full distribution allowlist, update its pinned digests and public edition receipts, check the final staged tree, and obtain explicit owner approval for publication. Raw captures, private decision material and the preview directory stay outside Pages.
