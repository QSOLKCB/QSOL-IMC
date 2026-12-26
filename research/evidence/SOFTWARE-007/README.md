# SOFTWARE-007 · 2D Lab v1.0.0

[Open 2D Lab](https://qsolkcb.github.io/2DLab/) · [SDK examples](https://qsolkcb.github.io/2DLab/examples/sdk/) · [GitHub release](https://github.com/QSOLKCB/2DLab/releases/tag/v1.0.0) · [Source and asset hashes](releases.json) · [Replay results](results.json)

**LAB2D-100** describes the first release of *2D Lab — The Game Making Laboratory*. Cite this edition for the six playable scenes, seven creation tools, three strategy games and JavaScript SDK 1.0.0. The browser lab lets a player edit a sprite, test it in a platformer and reuse the animation in a separate game. In the Pattern Workshop, a recorded route makes it possible to compare two projectile patterns with identical movement.

## Identity and credit

GitHub release 498497313 was published at 2026-12-26 14:25:30 UTC, already 27 December in Adelaide. The catalogue follows the UTC publication date. The proposed accession date is 27 December 2026. The v1.0.0 tag resolves to [48e11c7](https://github.com/QSOLKCB/2DLab/tree/48e11c7acf1f9c52bd811d4734b5e6f8f8f8c0dc). The later [README update](https://github.com/QSOLKCB/2DLab/pull/13) is outside the tag. This release postdates the SOFTWARE-003 census, which remains a historical snapshot.

The release and tagged [NOTICE](https://github.com/QSOLKCB/2DLab/blob/48e11c7acf1f9c52bd811d4734b5e6f8f8f8c0dc/NOTICE) credit Trent Slade (QSOL-IMC) and contributors. The citation names Trent Slade, the individual identified there, using the institute’s ORCID record. There is no tagged CITATION.cff. The version DOI is unknown. The Apache-2.0 notice credits Level-Edit for terrain movement and the example map, and VANILLAJS for timing, motion and sprite modules. The implementation retains their notices.

## Check the release

Download [2DLab-v1.0.0.zip](https://github.com/QSOLKCB/2DLab/releases/download/v1.0.0/2DLab-v1.0.0.zip) and [2DLab-v1.0.0-SHA256SUMS.txt](https://github.com/QSOLKCB/2DLab/releases/download/v1.0.0/2DLab-v1.0.0-SHA256SUMS.txt) into the same directory. Both downloaded files matched their published byte counts and SHA-256 digests. The checksum list names a separate release note. Its digest matches the bundled `RELEASE-NOTES.md`. The lab and SDK landing pages matched their tagged HTML files at review time. The live site can change.

To repeat the offline checks from the QSOL-IMC root, supply a trusted local 2DLab clone containing the tag and the directory with the two downloads. The recorded environment used Linux, Python 3.12.16, Git and Bun 1.3.6.

```sh
review=research/evidence/SOFTWARE-007
uv run --offline --no-project python -B "$review/replay.py" ../2DLab ../downloads > replay-007.json
diff -u "$review/results.json" replay-007.json
```

The [replay](replay.py) checks the tag, tree and selected file hashes in a fresh temporary checkout. It runs the test suite, builds the portable lab and SDK, exercises the kit in isolation, checks the archive inventory and compares three rebuilt files byte for byte. The launcher and outer ZIP are checked by digest only.

| Check | Observed result |
| --- | --- |
| Bun suite | 130 passed and 0 failed |
| Base Command | 1,000 seeded matches, 509,647 ticks and 51,411 purchase attempts |
| Tactical Command | 1,000 seeded matches, 31,927 orders, 218 overwatch reactions and 674 cover events |
| Rebuild | The lab HTML, SDK examples HTML and SDK ZIP matched the download |

These checks cover the supplied scenarios and build environment. They do not establish game balance or compatibility with every browser. The institute publishes metadata and external links. GitHub hosts the release files. AI assisted with the catalogue and replay. The review is not independent peer review.
