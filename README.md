# Risk and Coverage in Selective Question Answering across Published Arabic Benchmark Versions

Fahad AlGhamdi · R4 · 18 December 2026

[Revision archive v2.0.4](https://github.com/FahadGhamdi/arabic-dialect-abstention/releases/tag/v2.0.4) · [Original submission v1.0](https://github.com/FahadGhamdi/arabic-dialect-abstention/tree/v1.0)

Version 2.0.4 aligns Section 4.5.4 with the probability bands in Table A24 and keeps the Gemma-2-9B label together in seven appendix tables. All estimates, intervals, figures and table identifiers are unchanged from v2.0.3. See [Supplementary Tables S1–S6](Supplementary_Tables_R4.pdf) and the [table map](docs/TABLE_MAP.md).

For the journal deposit, download **Supplementary_Materials_R4.zip** from the release. Compare its SHA-256 with the adjacent checksum and unpack it. The current typesetting source is in [manuscript](manuscript/README.md). The [file index](manuscript/docs/FILE_INDEX.md) identifies the inputs for each table and figure.

## Verification

From the unpacked archive root, run the read-only integrity and numerical checks before regenerating any files.

```sh
python3 -B tools/verify_revision.py
python3 -B tools/verify_supplement.py
```

The full stored-score replay uses Python 3.11.16 with the packages in requirements-revision.txt on a POSIX system. The reference machine ran macOS with AC power and at least 8 GiB of available RAM and 10 GiB of free disk. Use the recorded environment for strict comparisons. In that environment run

```sh
python3 -B tools/replay_revision.py
python3 -B tools/check_r2d_points.py
python3 -B tools/verify_risk_boundary.py
```

The first command runs the five correction stages in a temporary directory, retaining the released text-router assignments, and compares the 19 CSV payloads, decompressing gzip files before comparison. The second compares the archived point estimates with a separate supplied point table. The third reconstructs the two bootstrap sequences for the fixed risk intervals. See [R4 verification](docs/R4_VERIFICATION.md) for the scope and the small difference in the separate comparison. Instructions for regenerating the tables and figures are in [manuscript/README.md](manuscript/README.md).

## Evidence and limits

- Current conformal estimates, intervals, draw files and verification reports are under results/round2c/. The source folders from earlier stages are retained to reproduce the historical comparisons and unchanged endpoints. The correction and the historical formula are described in [the correction protocol](docs/CONFORMAL_CONSISTENCY_CORRECTION.txt).
- Original scores, split keys, analysis plans, scripts and dated records are preserved. The original figures at repository root and the v1.0 PDF under historical_submission/ are historical. Use manuscript/figures/ for R4.
- The [analysis plan](ANALYSIS_PLAN.md), [pilot notes](PILOT_NOTES.md) and dated protocols support Table A1. Earlier documents describe their own stage and may use older terminology, paths and numerical conventions. This release supersedes their reproduction instructions for the corrected conformal outputs.
- The screen records are model judgments. The release contains no new human ratings. The data support comparisons among published benchmark versions under the evaluated prompts. They cannot establish a causal effect of dialect.
- Source question texts and model weights are excluded. The archived router assignments support downstream calculations. Rebuilding the text router or mapping generated letters from text requires the original text inputs. Repeating inference also requires the models. Exact historical weight revisions and the complete original inference environment are unavailable. See [the original submission audit](docs/SUBMISSION_AUDIT.md) and [the revision environment](docs/REVISION_ENVIRONMENT.json).
- See LICENSE and LICENSE-DATA.md for reuse terms. Publisher template files and external resources retain their own terms.
