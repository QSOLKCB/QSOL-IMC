# SOFTWARE-013 · Nine game development releases

[Release register](releases.json) · [Offline checker](replay.py) · [Recorded results](results.json)

Trent Slade (QSOL-IMC, [ORCID](https://orcid.org/0009-0002-4515-9237)) published these nine editions under the QSOLKCB organisation via @EmergentMonk on 29 December 2026 UTC. The catalogue uses the GitHub publication date for each release. The review took place on 30 December in Adelaide.

| Directory and live project | Release | Citation | Source | Files | Assets |
| --- | --- | --- | --- | ---: | ---: |
| #100 · [GameTricks](https://qsolkcb.github.io/GameTricks/) | [v1.0.0](https://github.com/QSOLKCB/GameTricks/releases/tag/v1.0.0) | GAMETRICKS-100 | [`4f2cb8705929`](https://github.com/QSOLKCB/GameTricks/tree/4f2cb8705929e9fa1681a0df31b4f0317bd52784) | 141 | 0 |
| #74 · [2DLab](https://qsolkcb.github.io/2DLab/) | [v2.0.0](https://github.com/QSOLKCB/2DLab/releases/tag/v2.0.0) | LAB2D-200 | [`c68456334978`](https://github.com/QSOLKCB/2DLab/tree/c68456334978c852c52258d2df84bbd3499beb19) | 301 | 7 |
| #103 · [3DLab](https://qsolkcb.github.io/3DLab/) | [v2.0.0](https://github.com/QSOLKCB/3DLab/releases/tag/v2.0.0) | LAB3D-200 | [`b4d36108ecdd`](https://github.com/QSOLKCB/3DLab/tree/b4d36108ecdd020bf985d882b47abc6d28d0f73d) | 423 | 8 |
| #101 · [Demolab](https://qsolkcb.github.io/Demolab/) | [v2.0.1](https://github.com/QSOLKCB/Demolab/releases/tag/v2.0.1) | DEMOLAB-201 | [`c7db817bc27b`](https://github.com/QSOLKCB/Demolab/tree/c7db817bc27b9d4e8434c5ff74847778ab21e912) | 164 | 4 |
| #104 · [VANILLAJS](https://qsolkcb.github.io/VANILLAJS/) | [v4.0.0](https://github.com/QSOLKCB/VANILLAJS/releases/tag/v4.0.0) | VANILLAJS-400 | [`5cbb36099015`](https://github.com/QSOLKCB/VANILLAJS/tree/5cbb36099015dbc24bd08876a1548447e7d650a3) | 3,215 | 5 |
| #105 · [WEAPON-MODEL-FOUNDRY](https://qsolkcb.github.io/WEAPON-MODEL-FOUNDRY/) | [v2.0.0](https://github.com/QSOLKCB/WEAPON-MODEL-FOUNDRY/releases/tag/v2.0.0) | WMF-200 | [`26cd60fa79ad`](https://github.com/QSOLKCB/WEAPON-MODEL-FOUNDRY/tree/26cd60fa79ad98a9b0575c8086210de5db332789) | 345 | 6 |
| #106 · [RailShooterLab](https://qsolkcb.github.io/RailShooterLab/) | [v2.0.0](https://github.com/QSOLKCB/RailShooterLab/releases/tag/v2.0.0) | RSL-200 | [`226963f2c6d3`](https://github.com/QSOLKCB/RailShooterLab/tree/226963f2c6d3226a65ed405ff7b77056a9965513) | 207 | 2 |
| #107 · [Outruin3D](https://qsolkcb.github.io/Outruin3D/) | [v2.0.0](https://github.com/QSOLKCB/Outruin3D/releases/tag/v2.0.0) | OUTRUIN3D-200 | [`9764dfc9c898`](https://github.com/QSOLKCB/Outruin3D/tree/9764dfc9c898e9b78ddd1e5baf7e44ebfa9d4198) | 316 | 3 |
| #108 · [Level-Edit](https://qsolkcb.github.io/Level-Edit/) | [v2.0.0](https://github.com/QSOLKCB/Level-Edit/releases/tag/v2.0.0) | LEVEL-EDIT-200 | [`e1b2ed6e285d`](https://github.com/QSOLKCB/Level-Edit/tree/e1b2ed6e285d60e750d6f644948851c39df47776) | 188 | 6 |

## What was verified

Each tag resolved to the commit in the register. Reconstructing the Git tree from each downloaded source archive matched GitHub’s tree ID across 5,300 files. The register also records SHA-256 for selected implementation, documentation and licence files. All nine root LICENSE files contain Apache-2.0.

All 41 attached assets (227,471,822 bytes) matched GitHub’s recorded size and SHA-256. The eight SHA256SUMS files cover the other 33 attachments exactly. CRC checks passed on 2,372 entries in 16 ZIP files. GameTricks supplied a tagged source tree and no separate release attachments. GitHub-generated source archives are counted separately from uploaded assets.

All nine project homepages responded during review. The live applications can change. For a reproducible citation use the accession and tagged source. The earlier [2D Lab release](../SOFTWARE-007/README.md), [GameTricks snapshot](../SOFTWARE-008/README.md) and [Demolab release](../SOFTWARE-009/README.md) retain their own citations.

### Repeat the checks

Use Python 3.11 or newer from the QSOL-IMC root. This optional retrieval step downloads public files into a fresh directory. Inspect the register first. The links refer to fixed commits and versioned assets.

```sh
review=research/evidence/SOFTWARE-013
mkdir software-013-inputs &&
uv run --no-project python - <<'PY'
import json, pathlib, subprocess
root = pathlib.Path('software-013-inputs')
data = json.loads(pathlib.Path('research/evidence/SOFTWARE-013/releases.json').read_bytes())
for r in data['releases']:
    project = root / r['repository'].split('/')[1]
    project.mkdir()
    source = f"https://codeload.github.com/{r['repository']}/tar.gz/{r['commit']}"
    files = [(source, project.with_suffix('.tgz'))]
    files.extend((a['url'], project / a['name']) for a in r['assets'])
    for url, output in files:
        subprocess.run(['curl', '-fsSL', '--proto', '=https', '-o', str(output), url], check=True)
PY
```

Disconnect before replay. The checker reads archives without extracting or executing them.

```sh
review=research/evidence/SOFTWARE-013
uv run --offline --no-project python -I -B "$review/replay.py" software-013-inputs > replay-013.json &&
  diff -u "$review/results.json" replay-013.json
```

This check establishes file identity and consistency. GitHub supplies tag associations, release IDs, asset digests, authorship accounts and publication times. A local replay cannot independently authenticate those statements. Project benchmarks and gameplay outcomes come from the respective releases. This review did not repeat the original performance, device or gameplay tests.

QSOL-IMC publishes metadata and verification code. The projects retain their original notices, including adapted modules, artwork and third-party dependencies. See each accession’s rights statement and pinned files. No new DOI is asserted. AI assisted with metadata and checks. There was no independent peer review.
