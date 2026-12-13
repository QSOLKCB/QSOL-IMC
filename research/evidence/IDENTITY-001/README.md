# IDENTITY-001 — The Identity Boundaries

**QSOL-IMC — Research Sovereignty by Design**

Research note and source snapshot, version 1.0.0 · 13 December 2026

Prepared for owner editorial review. This is a repository research deposit candidate, not a DOI registration, original publisher deposit, independently peer-reviewed article or new formal proof. Trent Slade / QSOL-IMC directed the investigations and executed the local qualification; substantial AI assistance was used in derivation, implementation, analysis and drafting. Credit to the original project contributors and Jody Bruchon's yt-dlp-enhanced project; FIREFOX-001 acknowledges mbway's browser-settings proposal in yt-dlp/yt-dlp#13198. No donor browser code or data is redistributed here.

## Research question

Which identities must remain equal, and which distinctions must remain visible, when a review, test or resource selection changes its surrounding context?

Three engineering incidents motivate complementary conditional contracts. They are elementary equality, semantic projection and exact lookup relationships, not conservation laws or a claim of mathematical originality. Prior-art assessment is incomplete.

## 1. INV-007 — Review Freshness

$$
\operatorname{Fresh}(R,H)\iff SHA_R=SHA_H
$$

A review's trusted, complete Git commit identity must match the candidate head for exact revision alignment. An unchanged inline review thread can refer to a defect corrected elsewhere. An old review remains historical evidence; freshness does not imply correctness, approval, authenticity, security or an unchanged base/environment.

Observed in QSOL-IMC PR #28: the automated review targeted 0ca019bd6ab2d16fff11c05a03357ca447da775e while CI qualified corrected head 055102b26ff85c3459939c4ed33e506f277c1777. The one intervening commit corrected the citation digest reported by the review. CI had begun 51 seconds before the finding was published. Scheduling causation was not independently inspected.

[Exact source record](source/invariants/INV-007.md) · [Original PR](https://github.com/QSOLKCB/QSOL-IMC/pull/28)

## 2. INV-008 — Semantic Test Identity

$$
\operatorname{ID}(C,E_1)=\operatorname{ID}(C,E_2)
$$

For fixed logical case C, equality is required across environments with the same declared semantic projection. Deterministic structured encoding preserves equality, and recoverable distinct projections remain distinguishable. Incidental fixture allocations may be excluded only when their irrelevance is declared. Duplicate logical identities and changed outcomes must not be silently accepted.

FIREFOX-001 initially passed the configuration-home test in both serial and shard execution, but OPT rejected outcome parity. The absolute fixture path was recorded as a subtest parameter and included a temporary allocation. Stable case labels replaced path-derived labels, leaving inputs, assertions and OPT enforcement unchanged. The raw conflicting ledgers were not recovered; the diagnosis is inferred from source and before/after behaviour. Owner focused OPT verification and hosted seven-worker qualification passed. The latter accounted for 2,435 test identities (2,299 passes, 136 skips; 5,980 deselected). Equal identity alone does not imply equal outcomes.

[Exact source record](source/invariants/INV-008.md) · [Failed job](https://github.com/QSOLKCB/yt-dlp-enhanced/actions/runs/49077372696/job/150964438499) · [Successful job](https://github.com/QSOLKCB/yt-dlp-enhanced/actions/runs/49077955632/job/150966212954)

## 3. INV-009 — Explicit Selection

$$
\operatorname{Select}(P,D(E))=P
$$

Given an admitted immutable lookup snapshot containing one eligible literal resource P, exact lookup returns P independently of unrelated candidates, ordering and timestamps. Absent or denied requests refuse without fallback. Lexical identity is not inode identity, containment, authorization or protection against mutation, symlinks and races.

The historical Firefox-family implementation interpreted a literal root as a glob. Owner-run synthetic controls reproduced selection of profile1/cookies.sqlite when requesting profile[1]/cookies.sqlite. No real credential disclosure was observed. Escaping the root corrected literal discovery in the tested candidate. In the owner-run native LibreWolf 162.0-1 laboratory on Ubuntu 26.04.1 LTS, two disposable profiles with genuine schema-17 SQLite databases and distinct synthetic localhost cookies passed integrity and selection checks. Automatic selection chose the newer database, explicit selection recovered the older and bracket-named profiles, and 200 alternating extractions yielded zero observed cross-profile contamination. Flatpak and native legacy layouts were not live-qualified. This is bounded evidence, not a universal security guarantee.

[Exact source record](source/invariants/INV-009.md) · [Aggregate receipt](source/evidence/INV-009-LW-006.json) · [FIREFOX-001](https://github.com/QSOLKCB/yt-dlp-enhanced/pull/20)

## Evidence and custody

- INVARIANT merged source: ccbe80553955ee124d8e02a21eee53e8126ba11b; tree 1807e22ad3ff0dd18ad73c581ba7c471d9303760, matching owner-qualified PR #14 head ef1974aea55b8d4b34ea36008817d87a03c19175. PR #12 previously admitted INV-007.
- Owner terminal: 61 Python tests (5.786 s), six Bun tests (28 assertions), 28 founding Lean theorem audits, 45 frozen files, 17 historical evidence sources, two Hunter receipt replays. The Lean audit does not cover the three new contracts. These are reported owner results, not a new independent execution.
- Bounded models cover respectively 1,024 pairwise equality comparisons, 144 pairwise semantic identity comparisons, and 1,479 explicit-selection oracle checks. No universal production proof is established.
- FIREFOX-001 candidate 3ca56d30825ad2e30ac2a3dbf8969d0d819adea2; upstream jbruchon/yt-dlp-enhanced#18 was open at inspection. No acceptance inferred.
- LW-006 receipt SHA-256: dd061822f7fe41269b6d4c253559789ad4e569dba17634d53ee1e318b65ae725. The receipt lacks an embedded source SHA; its binding is owner-reported in the terminal and the preserved observation record.

The [manifest](manifest.json) identifies every selected source by commit, path, original blob, size and SHA-256. [Checksums](SHA256SUMS) cover the copied source files, including the [original licence](source/LICENSE). Source records retain their original historical status language. This note is a synthesis, not a replacement for them. No personal filesystem paths, browser databases, real cookies or private correspondence are included.

## Offline reproduction

From this directory:

    sha256sum -c SHA256SUMS
    cd source
    uv run --no-project python -m unittest discover -s tests -v

The snapshot contains the three references and their tests, not the complete INVARIANT project, Bun suite or Lean corpus. Use the pinned project checkout for full qualification. Hash checks establish byte identity, not experimental authenticity or scientific validity.

## Editorial status and corrections

Separate from the frozen bibliography, manuscript holdings, Alexandria editions and approved public website. See [editorial receipt](review.json). Owner editorial approval and separately qualified Pages admission are required before publishing the source snapshot through the website. Cite the local ID IDENTITY-001, version, source commit and relevant evidence. Submit corrections through the QSOL-IMC issue tracker and preserve prior versions. No DOI is assigned to this note. The separate OSF registration concerns the institutional preservation protocol, not these invariants.
