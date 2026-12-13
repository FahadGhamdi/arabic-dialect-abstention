# Revision archive v2.0.3 · 13 December 2026

This release accompanies R3 of *Risk and Coverage in Selective Question Answering across Published Arabic Benchmark Versions*. The original submission remains available at v1.0.

Six detailed tables now appear in Supplementary_Tables_R3.pdf. Tables S1–S2 report option-order checks, S3–S4 compare generated answers with letter scores and S5–S6 give discipline-specific results. The 45-page article retains all five main tables and 29 appendix tables. See the [table map](https://github.com/FahadGhamdi/arabic-dialect-abstention/blob/v2.0.3/docs/TABLE_MAP.md). Numerical results, table cells and figures are unchanged from v2.0.2. Section 4.3 now distinguishes the two archived bootstrap interval calculations for Qwen3 on the Moroccan version. The observed risk is identical in both.

The release supplies the corrected conformal results, resampling records, archived scores, text-free screening judgments, dated protocols, analysis and plotting code, and clean manuscript source. The R3 check repeats the stored-score calculations without new inference. The retained historical outputs document the effect of the correction.

Use Supplementary_Materials_R3.zip and its SHA-256 file for the exact journal archive. Run `python3 -B tools/verify_revision.py` and `python3 -B tools/verify_supplement.py` from the extracted directory. The separately downloadable PDF is also included in the archive. See [the verification record](https://github.com/FahadGhamdi/arabic-dialect-abstention/blob/v2.0.3/docs/R3_VERIFICATION.md) for scope and limits.
