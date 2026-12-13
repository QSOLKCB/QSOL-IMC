# Pages staging

The Pages workflow runs catalogue and distribution checks, Alexandria verification, manuscript checks and public staging tests. Pull requests exercise the proposed merge. A push to the final review branch tests its exact head. Both paths validate the public files with read-only permissions.

After the owner merges the qualified promotion, a push to `main` runs the same checks on the actual main commit. The workflow hashes the sorted public file ledger and compares it to the approved stage SHA-256. Only a successful main push can upload that checked directory. The deploy job reads live main again and deploys that run’s artifact when the commit still matches. GitHub Pages must use the GitHub Actions publishing source and allow automatic deployment to the public site.

From the checkout, use Python 3 to prepare an unused directory outside Git:

```bash
python3 -B tools/pages/stage.py /absolute/path/to/new-pages-stage
python3 -B -m unittest discover -v -s tools/pages -p 'test_*.py'
```

The staged homepage and catalogue retain eight reviewed source-collection references. The checkout preserves the original fifteen. The collection allowlist applies only to these two staged files. Other DOI references require the approved bibliography, the existing homepage software and registration exceptions, or the exact [research accession policy](../../research/accessions/README.md). Additional accession DOIs are limited to the generated manifest, machine catalogue, search index and the readers that explicitly reference them. The original-file exception still applies to independently verified holdings.

Use `python3 -B tools/pages/ledger.py /absolute/path/to/new-pages-stage /absolute/path/to/new-ledger` to write a new external receipt. It sorts strict UTF-8 names by byte value, emits the GNU text-mode separator and LF, and escapes backslashes, CR and LF with the leading escape marker. Symlinks, multiply linked or special files and invalid encodings fail closed. Diagnostics never enter the output file. Compare the entire receipt. Never strip a prefix or silently ignore malformed rows. The [qualification comparison](../../evidence/archive-008/compare.py) also checks the independent GNU pipeline.

The public bibliography, Living Library and research index now serve the 1,077 approved records. Their distribution policy explicitly lists each member and its SHA-256. The canonical records JSON retains the exact approved bytes, including proposal-era field values. The public approval receipt supplies the subsequent owner decision. The research study chronology continues to use its original 40-record evidence boundary. [Grand Library allowlist](../distribution/grand-library-allowlist.json) Every old record fragment still resolves. Non-selected legacy IDs have opaque, empty anchors. The historical DOI observation page and its JSON and CSV routes expose only the transitions for directly selected public DOI records. The transcript URL explains the narrowed scope in plain text.

The source-document manifest records each underlying document's original SHA-256, byte count, repository, commit, blob and path separately from the representation served. All four original document URLs render *Markdown locator text*. The local landing page provides opt-in access to the exact source repository and retains four byte-identical licence instruments. The eight entries in the staged checksum file cover the actual locator or licence bytes. A checksum for a locator cannot verify its upstream document. Compatibility Markdown routes link to the corresponding public catalogue views.

Review any changed asset, added publication or new hold against both its source and the policy. Update a digest only after reviewing the change. A different owner-approved metadata projection needs a new set of reviewed identities and paths. The candidate policy anticipates the reviewed ARCHIVE-004E mirror registry and homepage together and the ARCHIVE-004D archive citation. Unknown variants fail the build. Private evidence, historical source inputs, worktrees, code, dot directories, tracking files and arbitrary new files have no automatic route into the stage. The empty .nojekyll marker is explicitly listed.

This is a static site view. The retained recovery sources and the full historical version are available to private reviewers. The command verifies exact staged membership, link destinations, static HTML fragments and the directory groups that app.js creates. A live deployment and a real browser render require separate evidence.

## Open Library routes

`/preprints/` lists registry preprints and the admitted Authorea posted-content records. `/papers/` lists registered journal articles and conference papers. The pages use the approved records JSON for ordered bylines and persistent IDs. `/deposits/` lists the admitted Zenodo DOI records, links the two published preservation editions and distinguishes a verified Zenodo deposit from a submission package identified in a Git repository. The exact archaeology input is pinned in the staging policy. Staging generates only the three named pages and adds their navigation to the site homepage and Living Library.
