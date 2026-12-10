# Portable catalogue distribution

## Grand Library

From the reviewed checkout, build the approved 1,077-record metadata edition into a fresh output path with `python3 -B tools/distribution/grand_library.py /absolute/path/to/grand-library.zip`. The command verifies each allowlisted source and reads back every ZIP member. Open the restored `index.html` for the standalone library. The public Pages build uses these same library and bibliography files in the institute site. The ZIP's root page supplies standalone navigation. The raw records JSON retains the exact approved proposal bytes. The accompanying editorial receipt records the subsequent approval. [Public distribution allowlist](grand-library-allowlist.json)

## Original 40-record catalogue

This edition publishes the 40 existing v0.3.0 citations with programme search, record pages, citation downloads and archive attribution. It has its own static root. The full upstream website, private corpus, held cases and manuscript bytes have separate admission requirements.

The reviewed input paths and SHA-256 values are in [allowlist.json](allowlist.json). Each generated page is explicitly named. Builds read immutable regular blobs from the specified Git commit. The working directory, untracked files, repository internals and adjacent recovery workspace never become inputs. Change the reviewed digests and page list through review when admitting new content. The executing generator must also match the committed bytes. The catalogue retains stable local record IDs and URLs while rebuilding the original approved Alexandria CSL view, including citation types, dates, titles, author sequence and versions. Its bytes must reproduce the approved bibliography member SHA-256. The generated HTML and its search use those validated types. The catalogue covers the previously admitted creator bylines. Additional contributor information requires separate review. Source terms and the archive rights policy accompany the files.

From a checkout containing the reviewed commit, use a new ZIP path and a new restoration directory.

```sh
revision=$(git rev-parse HEAD)
python3 tools/distribution/distribute.py build --commit "$revision" --zip catalogue.zip
python3 tools/distribution/distribute.py verify --commit "$revision" --zip catalogue.zip
python3 tools/distribution/distribute.py restore --commit "$revision" --zip catalogue.zip --output restored
(cd restored && sha256sum --strict -c SHA256SUMS)
python3 tools/distribution/browser_smoke.py restored --chromium google-chrome
```

Serve the restored directory at the root or a subpath of a static host. Opening index.html directly also supports offline navigation. The four native download links carry an explicit filename and the exact bytes of the packaged citation exports, archive citation and rights notice in a data URL. This supports a user-initiated save from a local file origin with networking disabled. The standalone files remain at the same paths for direct access. All runtime scripts, styles, citations and internal pages are local. External DOI links are optional reader actions.

On a second host, obtain the expected outer SHA-256 and source commit independently. Compare the ZIP fingerprint before extraction. Run the verifier and restore commands against a checkout of that commit, compare the full restored file set and hashes, and retain a dated receipt. A verifier with only the owner-pinned ZIP can use Info-ZIP in an empty directory and GNU sha256sum against its SHA256SUMS. Verify the complete outer hash first. SHA256SUMS includes the release manifest; the outer hash covers the checksum file. The manifest lists all payloads, their source and rights, and the commit, Git tree and reviewed policy fingerprint.

To exercise the bounded mutation and integrity checks:

```sh
python3 tools/distribution/qualify.py --commit "$revision" --cycles 1000
```

The benchmark opens and verifies the entire ZIP for each cycle against a single trusted reconstruction. It records elapsed-time percentiles in milliseconds. Mutation probes also alter the raw ZIP's stored members. The browser test uses real loopback hosting at two mounts plus a separate file-URL run. It requires a browser-capable machine with loopback permitted.

## Browser evidence and owner verification

Verify a received ZIP with both the selected source commit and the separately supplied ZIP SHA-256. The same fingerprint option is available on the restore command. Each restored edition includes the original infrastructure licence and archive rights notice. Capture a new receipt whenever the source commit changes because the manifest identifies that commit and tree.

```sh
python3 tools/distribution/distribute.py verify --commit "$revision" --zip catalogue.zip --expected-sha256 "$approved_sha256"
```

The expanded acceptance suite drives an installed Chromium browser through an existing Playwright driver. It can use a local Playwright JavaScript module from a Python installation discovered through the browser cache. Set `PLAYWRIGHT_MODULE` to its absolute module directory to select a particular installation. The suite serves only the staged or restored file set on the loopback interface, checks the registered held DOI list before serving, and records results and screenshot SHA-256 values in a fresh private directory. Bun or Node can run it. Existing output directories are protected against overwrite.

```sh
bun tools/distribution/browser_acceptance.cjs portable "$restored_site" "$new_browser_output" research/records.json /usr/bin/google-chrome
```

Use `staged` for the combined, allowlisted 40-record website or `preview` for the separately retained 563-record private proposal. Verify the private proposal against its decision manifest before testing. Root and repository-subpath runs block nonlocal traffic and inspect browser errors, links, search, citations and download bytes. The full website includes the mirror links. The portable edition additionally runs from file URLs with the browser offline. The HTTP-only website and proposal use directory-index links supplied by a static server. A browser startup or loopback restriction leaves the corresponding runtime checks pending. Screenshots of a private proposal belong in private evidence.
