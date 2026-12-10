# Research preservation and independent restoration

**QSOL-IMC — Research Sovereignty by Design**

The institute preserves original bytes, credited contributions and work-specific terms. Research downloads use SHA-256 addresses. A new edition gets its own fingerprint. The public source catalogue records original filenames, byte counts, edition links and per-file terms. Earlier DOI and local edition identifiers keep their original meanings.

## Published Internet Archive editions

| Edition | Restored scope | ZIP bytes | SHA-256 |
| --- | --- | ---: | --- |
| [ALEXANDRIA-001 · infrastructure](https://archive.org/details/qsol-imc-v0-3-0-infrastructure-source) | 30 original infrastructure and licensing files plus preservation controls | 68,058 | `702b648897cacb0e9c1c48e5d89c72b2069f698e203277493d515798c5a6ca99` |
| [ALEXANDRIA-002 · public research selection](https://archive.org/details/qsol-imc-archive-002-public-selection-1) | Nine original research files from three works, the 40-record bibliography and supporting documentation | 1,359,575 | `0ae5a84b569346ecfd3c88b0b92fd0235d8eae7e8e5e66c194df00dec7818a5c` |

The owner retrieved each original ZIP and verified its identity, CRCs, restored files and complete checksum coverage. The [mirror registry](preservation/mirrors.json) preserves the edition-specific observations.

## ALEXANDRIA-003 · The Legacy Collection

The proposed item identifier is `qsol-imc-archive-006-legacy-collection`. The builder selects the verified public site, its 337 distinct original research files, per-file licences and provenance, scholarly catalogue, citation file and restoration instructions. All 297 Academia originals are accounted for. Source bytes already in the earlier holdings are reused. The published site, approved portable library and preservation edition contain only their specified public members. Keep the private recovery master in its existing custody.

Reproduce and restore this candidate from commit `deca997cd7b2a0d4c2a25e696538812c1117dc8b` with the [getting-started commands](GETTING_STARTED.md). Its 101,511,323-byte ZIP has SHA-256 `f7fadebddde930e1165fd5c5812d12ddab095619d5b4b7305dd59708c1a725f3`. The frozen receipt records 2,123 internal checksums. CI rebuilds that exact source in a separate checkout and compares the resulting receipt. Open `library/index.html` after restoration. External links are optional during local use.

The owner can authorize that exact ZIP and proposed Internet Archive item in a copy of `request.json`. The build and approval inspection are offline. Retain the private signed or recorded decision separately. Upload the authorized ZIP with its item metadata, then use a fresh output directory for a destination-specific read-back.

```bash
edition="$archive_run/alexandria-003"
uv run --no-project python -B tools/alexandria/mirrors.py \
  --registry "$edition/proposed-registry.json" inspect-approval ALEXANDRIA-003 \
  "$edition/qsol-imc-archive-006-legacy-collection.zip" /path/to/owner-decision.json
uv run --no-project python -B tools/alexandria/mirrors.py \
  --registry "$edition/proposed-registry.json" readback ALEXANDRIA-003 \
  "$archive_run/ia-readback" --location "owner workstation"
```

Record the returned identifier, observation time, received byte length and SHA-256, restored file count, and checksum coverage before marking this edition remotely verified. The two published items retain their existing receipt history. [Alexandria verification procedures](https://github.com/QSOLKCB/QSOL-IMC/blob/main/tools/alexandria/README.md)

## Source custody

The Academia source ZIP contains 47,665,960 expanded bytes and has SHA-256 `cc0c4d0a2aa875569a12280072bc49f284381b095352ec506683322ddc237c25`. Its public manifest records every original individually. The QAI-UFT source package preserves its ten original members and its printed CC BY 4.0 terms. The catalogue distinguishes its repository origin from the independently verified ETQ-303 Zenodo deposit.

The historical Grand Library remains reproducible under its pinned allowlist. Build the current public edition with `tools/pages/stage.py` and its portable ZIP with `tools/pages/portable_full_text.py`. [Licensing and attribution policy](LICENSING.md)

ARCHIVE-007 refines generated reader pages, search and citation exports. Its qualification compares all 337 original payload identities and both existing catalogue identity sets against the frozen ARCHIVE-006 edition. The v2.0.0 portable ZIP has its own verification receipt. Earlier Alexandria packages retain their edition-specific fingerprints and receipts.
