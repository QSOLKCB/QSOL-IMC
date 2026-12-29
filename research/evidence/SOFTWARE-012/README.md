# SOFTWARE-012 · VK subtitles and Windows updates in yt-dlp-enhanced

[Contribution register](contributions.json) · [Post-merge job results](checks.json) · [Offline check](replay.py)

Trent Slade (QSOL-IMC, [@EmergentMonk](https://github.com/EmergentMonk)) submitted two changes through [QSOLKCB’s fork](https://github.com/QSOLKCB/yt-dlp-enhanced). Jody Bruchon merged them into [yt-dlp-enhanced](https://github.com/jbruchon/yt-dlp-enhanced) on 29 December 2026 UTC, 30 December in Adelaide. This project builds on [yt-dlp](https://github.com/yt-dlp/yt-dlp).

**YTDLP-20261229** cites the two contributions to master. GitHub places the commits seven and eight commits after the [2026.12.25-enh tag](https://github.com/jbruchon/yt-dlp-enhanced/tree/84681450f2716094b01d9e7d513d99d8798d6716). The second commit has the first as its sole parent. The ten contributions in [SOFTWARE-010](../SOFTWARE-010/README.md) retain their original release citation.

## [PR #28](https://github.com/jbruchon/yt-dlp-enhanced/pull/28) · VK subtitle handling

A null subtitle title could abort a request to list video formats. The extractor now falls back to srt and en when the corresponding fields are unusable. It skips broken rows before they can displace valid tracks. Two live metadata checks described in the PR returned 17 and 42 formats. Both original responses reproduced the failure with the earlier extractor. No media download was needed.

Fred-Vatin reported [#27](https://github.com/jbruchon/yt-dlp-enhanced/issues/27). Mixs279 reported [yt-dlp #16530](https://github.com/yt-dlp/yt-dlp/issues/16530), 0xvd [investigated](https://github.com/yt-dlp/yt-dlp/issues/16530#issuecomment-4301926848), and WanHaes and danubedataflow supplied examples. Slade adapted [savvag44’s handling of language and title](https://github.com/yt-dlp/yt-dlp/pull/16761) and [ctengel’s title fix](https://github.com/yt-dlp/yt-dlp/pull/17173) with [dirkf’s rpartition suggestion](https://github.com/yt-dlp/yt-dlp/pull/17173#discussion_r4849795511).

## [PR #31](https://github.com/jbruchon/yt-dlp-enhanced/pull/31) · Windows self-update

The updater compares numeric versions while retaining the full -enh tag for downloads. The [release workflow](https://github.com/jbruchon/yt-dlp-enhanced/blob/d4a7daa01496a13bbc9526a6dcfe4be97549d663/.github/workflows/enhanced-update.yml) verifies the uploaded executable’s digest and file version before adding missing SHA2-256SUMS and _update_spec assets. Existing update policy is preserved. Fred-Vatin’s [#29](https://github.com/jbruchon/yt-dlp-enhanced/issues/29) concerned WinGet. This contribution supports the built-in -U command for compatible releases. WinGet packaging remains outside its scope.

The earlier [Windows qualification](https://github.com/QSOLKCB/yt-dlp-enhanced/actions/runs/52401362247/job/162090374998) passed 14 focused tests and skipped one POSIX-only test. With simulated responses it replaced a running fixture and retained the original. The published executable was inspected as data. A live update to a newly published release remains unverified.

## Post-merge checks on master

| Merge (UTC) | Quick Test | Core Tests | Workflow lint | Publication |
| --- | --- | --- | --- | --- |
| [#28 · e62fc29ea5](https://github.com/jbruchon/yt-dlp-enhanced/commit/e62fc29ea51ed567de4de154d50c394e5e68d0cc) · 19:10:34 | [1,943 passed](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593455906) | [13/13](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593455945) | [2/2](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593456101) | [Skipped](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593456002) |
| [#31 · d4a7daa014](https://github.com/jbruchon/yt-dlp-enhanced/commit/d4a7daa01496a13bbc9526a6dcfe4be97549d663) · 19:12:04 | [1,951 passed](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593721900) | [13/13](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593721434) | [2/2](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593721574) | [Skipped](https://github.com/jbruchon/yt-dlp-enhanced/actions/runs/52593721586) |

Each push passed 17 jobs. Quick Test includes a code check and a Linux test job with 640 skipped and 5,984 deselected. Core Tests adds six Ubuntu and seven Windows jobs. All 14 test logs per push showed five VK passes. On #31 each also showed eight new release tests passing. No test reruns appeared in these logs. GitHub skipped both publication jobs on each push. These checks establish integration on master only.

## Verify the evidence

Extract [the first archive](https://github.com/jbruchon/yt-dlp-enhanced/archive/e62fc29ea51ed567de4de154d50c394e5e68d0cc.tar.gz) and [the second archive](https://github.com/jbruchon/yt-dlp-enhanced/archive/d4a7daa01496a13bbc9526a6dcfe4be97549d663.tar.gz) into separate directories. From the QSOL-IMC root, supply the two source roots in order.

```sh
uv run --offline --no-project python -I -B research/evidence/SOFTWARE-012/replay.py ../upstream28 ../upstream31
```

The script checks SHA-256 for all seven changed files and the internal consistency of the saved job results. It runs no downloaded code. GitHub provides the identities, times and workflow outcomes. During review, the extracted Git trees matched both commit trees. On Linux CPython 3.12.16 the five VK tests passed on #28. The same five plus 15 updater tests passed on #31.

The [root licence](https://github.com/jbruchon/yt-dlp-enhanced/blob/d4a7daa01496a13bbc9526a6dcfe4be97549d663/LICENSE) is the Unlicense at both revisions. Third-party terms remain applicable. QSOL-IMC hosts metadata and verification material only. AI assisted with cataloguing and checks. No independent peer review is claimed.
