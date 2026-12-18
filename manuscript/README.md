# Risk and Coverage in Selective Question Answering across Published Arabic Benchmark Versions

R4 · 18 December 2026 · Applied Sciences · applsci-4725951

Open main.tex with pdfLaTeX. The local build sequence is pdfLaTeX, BibTeX, pdfLaTeX, pdfLaTeX. The supplied MDPI class and bibliography style are unchanged. The source includes the preconverted publisher logo, nine figure PDFs and all typeset tables. The class supplies draft publication fields.

The journal source dated 13 December is the comparison baseline. R4 contains five main tables and 29 appendix tables. Compile supplementary_tables.tex with pdfLaTeX until references resolve to produce Supplementary_Tables_R4.pdf, containing Tables S1–S6. Both documents use the same generated table fragments. The [numbering map](docs/TABLE_MAP.md) lists every location in both versions. For the current mapping use [the file index](docs/FILE_INDEX.md). The historical inventory under supplementary/ is superseded. Verified aggregates in results/round2c/ take precedence for all conformal analyses. See the [versioned companion](https://github.com/FahadGhamdi/arabic-dialect-abstention/releases/tag/v2.0.4) for draw files and the full verification workflow.

## Optional regeneration

Compilation needs no numerical software. To regenerate the displayed material, use a working copy of the full companion and the recorded Python environment. From the companion root run the following commands in order.

```sh
cd manuscript
python tools/make_appendix_tables.py
python tools/round2_tables.py
python tools/coverage_table.py
python tools/conformal_correction_table.py
python tools/revision_present.py .
python tools/round2_tie_tables.py
python tools/make_rotation_figure.py
cd ..
python tools/round2_figures.py --manuscript manuscript
```

Recompile main.tex and supplementary_tables.tex. From manuscript/ run `python tools/build_file_index.py main.aux supplementary_tables.aux` to refresh the index labels. The last plotting command depends on the full companion. Historical scripts are preserved for the original submission. The manuscript directory contains every file required for Overleaf compilation.
