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
