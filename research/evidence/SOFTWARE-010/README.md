# SOFTWARE-010 · Ten contributions to yt-dlp-enhanced

[YTDLP-20261225-ENH](../../accessions/manifest.json) · [Jody Bruchon’s release](https://github.com/jbruchon/yt-dlp-enhanced/releases/tag/2026.12.25-enh) · [Tagged source](https://github.com/jbruchon/yt-dlp-enhanced/tree/84681450f2716094b01d9e7d513d99d8798d6716) · [Commit register](contributions.json) · [Verification script](replay.py)

Trent Slade (QSOL-IMC, @EmergentMonk) submitted these changes through [the working fork](https://github.com/QSOLKCB/yt-dlp-enhanced). Jody Bruchon (@jbruchon) merged each pull request and published the enhanced release. The project builds on [yt-dlp](https://github.com/yt-dlp/yt-dlp). The [repository review, entry 156](../SOFTWARE-003/repositories.md) treats this as upstream work. The accession groups ten accepted contributions under one citation and leaves the project directory unchanged.

## What changed

| Pull request | Change | Merged (UTC) | Commit |
| --- | --- | --- | --- |
| [#4 · Parallel tests and maintenance](https://github.com/jbruchon/yt-dlp-enhanced/pull/4) | Added optional parallel test runs with serial comparison, preserved cookie state on load failure and tightened update checks, synchronisation and Linux build verification. | 2026-11-25 | [`f933a5e4f0`](https://github.com/jbruchon/yt-dlp-enhanced/commit/f933a5e4f099e6152f1671e52a5438355bdb41b5) |
| [#6 · Suno metadata](https://github.com/jbruchon/yt-dlp-enhanced/pull/6) | Read public song and share metadata while ignoring the silent keep-alive stream. | 2026-11-26 | [`66f7d57f22`](https://github.com/jbruchon/yt-dlp-enhanced/commit/66f7d57f22e4ada2aaa389eb3c41112f3dd991d6) |
| [#10 · Fragment deduplication and date parsing](https://github.com/jbruchon/yt-dlp-enhanced/pull/10) | Used invariants to avoid redundant work, refined date parsing and preserved URL metadata. | 2026-12-05 | [`24d4ae5802`](https://github.com/jbruchon/yt-dlp-enhanced/commit/24d4ae58021ff7620e3d8bdac36d15b3f2e80da6) |
| [#11 · HTTP byte ranges and DASH](https://github.com/jbruchon/yt-dlp-enhanced/pull/11) | Kept explicit byte ranges across retries and assembled supported DASH presentations only when all required parts were available. | 2026-12-03 | [`fc679eddee`](https://github.com/jbruchon/yt-dlp-enhanced/commit/fc679eddee637b5c615a6471fbc1c2096a44e660) |
| [#13 · HTTP header normalisation](https://github.com/jbruchon/yt-dlp-enhanced/pull/13) | Aligned header handling across requests, redirects and proxy authentication. | 2026-12-05 | [`9c68ff6036`](https://github.com/jbruchon/yt-dlp-enhanced/commit/9c68ff6036c43ada9b07e6ec1e6693a7bc6f7628) |
| [#14 · XML and WebSocket parsing](https://github.com/jbruchon/yt-dlp-enhanced/pull/14) | Bounded numeric XML character conversion and handled repeated WebSocket response headers. | 2026-12-03 | [`b2088fddda`](https://github.com/jbruchon/yt-dlp-enhanced/commit/b2088fddda0745f9e73c06e488ddd414524f9a23) |
| [#15 · Header regression test](https://github.com/jbruchon/yt-dlp-enhanced/pull/15) | Aligned the fragment deduplication test from PR #10 with the header spelling rules in PR #13. This change affected tests only. | 2026-12-06 | [`36ce22c6a8`](https://github.com/jbruchon/yt-dlp-enhanced/commit/36ce22c6a872b5d2317ae601eb509092ed62bb88) |
| [#16 · Empty query fields](https://github.com/jbruchon/yt-dlp-enhanced/pull/16) | Preserved empty fields such as the gap in b=2&&c=3 when updating encoded URLs. | 2026-12-12 | [`9482d6bf97`](https://github.com/jbruchon/yt-dlp-enhanced/commit/9482d6bf97e5f11417bf984e86a7e7e3b883f99d) |
| [#17 · TED dubbed audio](https://github.com/jbruchon/yt-dlp-enhanced/pull/17) | Added opt-in dubbed HLS audio while preserving the original language by default. | 2026-12-12 | [`b2c8003886`](https://github.com/jbruchon/yt-dlp-enhanced/commit/b2c800388631899c8696c3eca20f186f637e605c) |
| [#18 · LibreWolf and Firefox profiles](https://github.com/jbruchon/yt-dlp-enhanced/pull/18) | Added Linux LibreWolf profile discovery, including Flatpak, and corrected Firefox profile selection and XDG path handling. | 2026-12-14 | [`2c6dcf81f9`](https://github.com/jbruchon/yt-dlp-enhanced/commit/2c6dcf81f9275b3357125e932d4a473fed23330f) |

PR #10 credits yt-dlp’s earlier work on [fragment deduplication](https://github.com/yt-dlp/yt-dlp/pull/17923), [dates](https://github.com/yt-dlp/yt-dlp/pull/17854) and [URL metadata](https://github.com/yt-dlp/yt-dlp/pull/17851). PR #17 credits the [dubbed stream metadata](https://github.com/yt-dlp/yt-dlp/pull/18156) identified upstream. Cite the individual pull request for a particular change. Cite Bruchon’s release when referring to the complete program.

## Which release contains the work?

GitHub release 498668862 was published on 26 December 2026 at 17:26:19 UTC (27 December in Adelaide). The date in the tag differs from the publication date. The tag resolves to `84681450f2716094b01d9e7d513d99d8798d6716`. The [previous release](https://github.com/jbruchon/yt-dlp-enhanced/releases/tag/2026.11.23) predates all ten merges.

On 27 December we checked GitHub’s release and tag records, each pull request’s author, source repository, merge identity and maintainer, and each merge commit’s tree. For each merge, the GitHub comparison with the December tag returned that merge as the common ancestor. The comparison with the November tag placed it outside the earlier release. The register records the number of commits reachable from the December tag beyond each merge (`ahead_by`). This count includes all branches in the history.

[PR #25](https://github.com/jbruchon/yt-dlp-enhanced/pull/25) merged 12 seconds after publication. Its [commit](https://github.com/jbruchon/yt-dlp-enhanced/commit/842414224d26a65d39cb08c798e783380b73f2d1) has the release commit as its parent. [PR #26](https://github.com/jbruchon/yt-dlp-enhanced/pull/26) addresses a later updater test failure. Neither belongs to this release.

## Repeat the checks

With a full local clone of jbruchon/yt-dlp-enhanced containing both tags, run the following from QSOL-IMC.

```sh
uv run --offline --no-project python -B research/evidence/SOFTWARE-010/replay.py ../yt-dlp-enhanced
```

The script reads Git objects without checking out or running third-party code. The local Git replay verifies tag targets, trees, licence blob, ancestry and counts. Git cannot establish GitHub account names, pull request numbers or publication times. Check those against the linked GitHub records.

The scope is source history. The review does not establish that every line survived unchanged, test a release binary or measure performance. The [tagged licence](https://github.com/jbruchon/yt-dlp-enhanced/blob/84681450f2716094b01d9e7d513d99d8798d6716/LICENSE) is the Unlicense. Preserve applicable third-party notices. QSOL-IMC publishes descriptive metadata and links only. AI assisted with evidence collection and presentation. There was no independent peer review.
