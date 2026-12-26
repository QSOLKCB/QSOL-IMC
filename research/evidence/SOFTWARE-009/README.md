# SOFTWARE-009 · Demolab v0.9.0 — The Curve Editor

[Studio](https://qsolkcb.github.io/Demolab/) · [Curve editor](https://qsolkcb.github.io/Demolab/#curve) · [Relay Run](https://qsolkcb.github.io/Demolab/#cartridge) · [GitHub release](https://github.com/QSOLKCB/Demolab/releases/tag/v0.9.0) · [File hashes](releases.json) · [Local results](results.json)

Demolab is project **#101** in the directory. **DEMOLAB-090** identifies the software edition. In the Curve Editor, change a point in the synthetic Ion trail data, edit a generated note in the tracker and compare the result with the original. A saved recipe retains the mapping and edit history. The cartridge SDK lets a game load a bank and replay timed events.

## Edition and attribution

GitHub published release 498639499 on 26 December 2026 at 16:52:33 UTC, already 27 December in Adelaide. The catalogue uses the UTC publication date and a proposed accession date of 27 December. The tag points to [eab6966](https://github.com/QSOLKCB/Demolab/tree/eab6966f6b700ee472c9a9c8ec29489d184dd9aa). The version DOI is unknown.

The release and [NOTICE](https://github.com/QSOLKCB/Demolab/blob/eab6966f6b700ee472c9a9c8ec29489d184dd9aa/NOTICE) credit Trent Slade / QSOL-IMC and contributors. The citation uses the named author and the institute’s ORCID record. The Apache-2.0 notice identifies Gmakyr’s adapted speech data, Circuit Overdrive’s sequencer design and influences from SPECTRAL and VANILLAJS. Retain the licence and notices when redistributing the software. QSOL-IMC hosts metadata and verification instructions. GitHub hosts the Linux download.

## Repeat the release checks

Use a trusted local clone containing the tag and the [Linux x86-64 archive](https://github.com/QSOLKCB/Demolab/releases/download/v0.9.0/Demolab-v0.9.0-linux-x86_64.tar.gz). The [replay](replay.py) runs the published binaries and tagged tests in a temporary checkout. It checks the archive’s exact size and SHA-256 before using its contents. The local run used Python 3.12.16, Git, Bun 1.3.6 and GCC 14.2.0 as cc.

```sh
review=research/evidence/SOFTWARE-009
uv run --offline --no-project python -B "$review/replay.py" ../Demolab \
  ../downloads/Demolab-v0.9.0-linux-x86_64.tar.gz > replay-009.json
diff -u "$review/results.json" replay-009.json
```

- The archive matched GitHub’s digest and byte count. Of its 51 files, 46 matched the checkout. The remaining five were the CLI, native demo, shared library, WebAssembly module and bank.
- Bundling the released WASM with the tagged web sources reproduced index.html byte for byte. The live studio matched this HTML at review time. Repacking the Relay Run bank reproduced the distributed file.
- The CLI, C99 cartridge and WebAssembly runtime checks passed. The tagged suite compared 169 native and WASM requests. The sweep covered 6,500 stock effect renders with no silent or clipped takes and no duplicate hashes within each test group.

Separately, the tagged browser suite passed in Chromium 141.0.7390.0 with the release binaries. It exercised curve and tracker edits, save and reopen, offline playback, exports and the project path on a local server. The [upstream workflow](https://github.com/QSOLKCB/Demolab/actions/runs/51976529555) compiled the release with Rust 1.90.0 and reported 59 passing Rust tests. The local replay uses the published binaries and does not recompile Rust.

Byte comparisons cover the supplied fixtures. They do not establish listening quality, real-time latency or compatibility with other devices. AI assisted with metadata and verification. These project checks have no independent peer review.
