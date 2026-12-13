# Risk and Coverage in Selective Question Answering across Published Arabic Benchmark Versions

Fahad AlGhamdi · R3 · 13 December 2026

[Revision archive v2.0.3](https://github.com/FahadGhamdi/arabic-dialect-abstention/releases/tag/v2.0.3) · [Original submission v1.0](https://github.com/FahadGhamdi/arabic-dialect-abstention/tree/v1.0)

Release v2.0.3 places six detailed tables in [Supplementary Tables S1–S6](Supplementary_Tables_R3.pdf). The [numbering map](docs/TABLE_MAP.md) connects the previous and current manuscript locations. The scores, numerical outputs and figure files are unchanged from v2.0.2. Section 4.3 now distinguishes the two archived bootstrap interval calculations for Qwen3 on the Moroccan version. The observed risk is identical in both.

For the journal deposit, download **Supplementary_Materials_R3.zip** from the release. Compare its SHA-256 with the adjacent checksum and unpack it. The current typesetting source is in [manuscript](manuscript/README.md). The [file index](manuscript/docs/FILE_INDEX.md) identifies the inputs for each table and figure.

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

The first command runs the five correction stages in a temporary directory, retaining the released text-router assignments, and compares the 19 CSV payloads, decompressing gzip files before comparison. The second compares the archived point estimates with a separate supplied point table. The third reconstructs the two bootstrap sequences for the fixed risk intervals. See [R3 verification](docs/R3_VERIFICATION.md) for the scope and the small difference in the separate comparison. Instructions for regenerating the tables and figures are in [manuscript/README.md](manuscript/README.md).

## Evidence and limits

- Current conformal estimates, intervals, draw files and verification reports are under results/round2c/. The source folders from earlier stages are retained to reproduce the historical comparisons and unchanged endpoints. The correction and the historical formula are described in [the correction protocol](docs/CONFORMAL_CONSISTENCY_CORRECTION.txt).
- Original scores, split keys, analysis plans, scripts and dated records are preserved. The original figures at repository root and the v1.0 PDF under historical_submission/ are historical. Use manuscript/figures/ for R3.
- The [analysis plan](ANALYSIS_PLAN.md), [pilot notes](PILOT_NOTES.md) and dated protocols support Table A1. Earlier documents describe their own stage and may use older terminology, paths and numerical conventions. This release supersedes their reproduction instructions for the corrected conformal outputs.
- The screen records are model judgments. The release contains no new human ratings. The data support comparisons among published benchmark versions under the evaluated prompts. They cannot establish a causal effect of dialect.
- Source question texts and model weights are excluded. The archived router assignments support downstream calculations. Rebuilding the text router or mapping generated letters from text requires the original text inputs. Repeating inference also requires the models. Exact historical weight revisions and the complete original inference environment are unavailable. See [the original submission audit](docs/SUBMISSION_AUDIT.md) and [the revision environment](docs/REVISION_ENVIRONMENT.json).
- See LICENSE and LICENSE-DATA.md for reuse terms. Publisher template files and external resources retain their own terms.
