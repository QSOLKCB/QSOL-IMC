# Pages staging

The existing Pages workflow builds a fresh public staging directory after validation. Its upload step takes that directory as its only input. The retained policy names every copied or generated public file and pins the copied source bytes.

From the checkout, use Python 3 to prepare an unused directory outside Git:

```bash
python3 -B tools/pages/stage.py /absolute/path/to/new-pages-stage
python3 -B -m unittest discover -v -s tools/pages -p 'test_*.py'
```

The staged homepage and catalogue retain eight reviewed source-collection references. The checkout preserves the original fifteen. The collection allowlist applies only to these two staged files. All other staged DOI references must belong to the approved public bibliography.

The public bibliography, Living Library and research index now serve the 1,077 approved records. Their distribution policy explicitly lists each member and its SHA-256. The canonical records JSON retains the exact approved bytes, including proposal-era field values. The public approval receipt supplies the subsequent owner decision. The research study chronology continues to use its original 40-record evidence boundary. [Grand Library allowlist](../distribution/grand-library-allowlist.json) Every old record fragment still resolves. Non-selected legacy IDs have opaque, empty anchors. The historical DOI observation page and its JSON and CSV routes expose only the transitions for directly selected public DOI records. The transcript URL explains the narrowed scope in plain text.

The source-document manifest records each underlying document's original SHA-256, byte count, repository, commit, blob and path separately from the representation served. All four original document URLs render *Markdown locator text*. The local landing page provides opt-in access to the exact source repository and retains four byte-identical licence instruments. The eight entries in the staged checksum file cover the actual locator or licence bytes. A checksum for a locator cannot verify its upstream document. Compatibility Markdown routes link to the corresponding public catalogue views.

Review any changed asset, added publication or new hold against both its source and the policy. Update a digest only after reviewing the change. A different owner-approved metadata projection needs a new set of reviewed identities and paths. The candidate policy anticipates the reviewed ARCHIVE-004E mirror registry and homepage together and the ARCHIVE-004D archive citation. Unknown variants fail the build. Private evidence, historical source inputs, worktrees, code, dot directories, tracking files and arbitrary new files have no automatic route into the stage. The empty .nojekyll marker is explicitly listed.

This is a static site view. The retained recovery sources and the full historical version are available to private reviewers. The command verifies exact staged membership, link destinations, static HTML fragments and the directory groups that app.js creates. A live deployment and a real browser render require separate evidence.

## Open Library routes

`/preprints/` lists registry preprints and the admitted Authorea posted-content records. `/papers/` lists registered journal articles and conference papers. The pages use the approved records JSON for ordered bylines and persistent IDs. `/deposits/` lists the admitted Zenodo DOI records, links the two published preservation editions and distinguishes a verified Zenodo deposit from a submission package identified in a Git repository. The exact archaeology input is pinned in the staging policy. Staging generates only the three named pages and adds their navigation to the site homepage and Living Library.
