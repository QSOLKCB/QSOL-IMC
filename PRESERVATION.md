# Research preservation policy

**QSOL-IMC — Research Sovereignty by Design**

Research sovereignty is a design requirement: the archive aims to keep research recoverable, attributable and independently verifiable even when a distribution service becomes unavailable. This is a preservation objective, not a claim that all artifacts are already independently archived.

- Apply [Academic Standards](ACADEMIC_STANDARDS.md) to new admissions and material changes. Review receipts are evidence of recorded checks, not proof of scientific validity or permission to publish.
- The local authoritative archive and independent backups must not depend on any one host.
- Never silently overwrite admitted publication versions. Record original publication date separately from recovery date.
- Preserve historical DOI strings as evidence, not as a promise of availability or authority. Record observations with dates; never infer withdrawal across all records from one record.
- Source references are not local archival copies. Admit bytes only after attribution, redistribution rights and privacy checks; record SHA-256, size, source commit/path, license and review status. A repository-level software license does not automatically clear every embedded artifact.
- Keep claims, evidence, symbolic mappings and physical validation separate; do not imply peer review or physical results without evidence.
- Preserve source provenance, collaborators' attribution and limitations. Do not publish personal disputes or private evidence as part of the scientific catalogue.
- Use portable static output and test restoration without network access. External repository links are optional navigation, not offline evidence.
- Keep the current Pages URL and existing project anchors stable. Later independent hosting should mirror verified static output; canonical-domain policy is deferred until a domain is chosen.

The initial catalogue is a source index, not a completed preservation audit. It contains no locally recovered publication bytes and no independently checked DOI availability.

## Verified Internet Archive editions

PUBLISHED — REMOTELY RETRIEVED — HASH VERIFIED — RESTORED ON OWNER WORKSTATION. The owner downloaded the original ZIPs. Local checks verified both ZIP lengths and SHA-256 digests, CRCs and the identity of every file in the owner’s restorations and in two fresh directories.

| Internet Archive original | Bytes | Internal checksums | SHA-256 |
| --- | ---: | ---: | --- |
| [30-file infrastructure and licensing subset](https://archive.org/details/qsol-imc-v0-3-0-infrastructure-source) | 68,058 | 35/35 | `702b648897cacb0e9c1c48e5d89c72b2069f698e203277493d515798c5a6ca99` |
| [Research selection 1](https://archive.org/details/qsol-imc-archive-002-public-selection-1) | 1,359,575 | 16/16 | `0ae5a84b569346ecfd3c88b0b92fd0235d8eae7e8e5e66c194df00dec7818a5c` |

The infrastructure ZIP contains 30 of the 110 files in the v0.3.0 release tree and six preservation files. The research ZIP contains nine original files from three works, the corrected 40-record bibliography and its supporting documentation. Rights and creator order follow each original work. Verification on a second host remains pending. The [mirror registry](preservation/mirrors.json) records the scope and time of the local inspection.
