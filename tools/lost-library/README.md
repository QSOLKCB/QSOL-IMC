# Lost Library private recovery inventory

The extractor reads regular PDF, DOCX and text occurrences in named source collections and records their original byte lengths and SHA-256 digests. Use a new private destination outside every checkout and collection. It invokes the local Poppler text/metadata readers with resource bounds and reads only selected DOCX XML parts. Hyperlinks and embedded objects remain inert. A collection may contain multiple occurrences of the same content. Source layout determines occurrence identity.

```bash
umask 077
work=$(mktemp -d)
python3 -B tools/lost-library/inventory.py extract \
  --collection Authorea /private/authorea --collection Academia /private/academia \
  --principal "Trent Slade" --out "$work/extraction.json"
```

Use the second command with a reviewed reference digest for each input. The master member list supplies path, SHA-256, size, scope and limits. The existing vault queue supplies occurrence-scoped decisions. The attribution audit supplies DOI-scoped evidence classes. Review the provenance and expected pins of these private files before comparison.

```bash
python3 -B tools/lost-library/inventory.py compare \
  --extract "$work/extraction.json" "$EXTRACTION_SHA" \
  --master "$MASTER_MEMBERS" "$MASTER_SHA" --vault "$VAULT_QUEUE" "$VAULT_SHA" \
  --audit "$ATTRIBUTION_AUDIT" "$AUDIT_SHA" --out "$work/inventory.json"
python3 -B -m unittest discover -s tools/lost-library
```

Printed observations retain page and extracted-line locators, or DOCX paragraph positions. Embedded PDF and DOCX metadata, printed title candidates, labelled credits, unlabeled name candidates, repository links, ORCID checksum results, licence mentions and DOI roles have separate fields. Compare the printed layout for author order and role. A review can identify both a reviewer and the authors of its subject. Preprint wrappers and second-page manuscript openings are separately inspectable. Searchable text extraction has incomplete coverage of scanned pages, diagrams, wrapped links, nonstandard typography and embedded objects. Preserve a separate dated and hash-bound visual review for additional observations.

Shared titles, repeated identifiers, keyword matches and membership in a collection provide investigation leads. Alternative versions require direct edition evidence. Exact matches inherit no rights decisions. Every new occurrence remains private pending individual attribution, privacy, third-party and redistribution review. This tool has no publication or account operations.
