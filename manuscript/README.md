# Risk and Coverage in Selective Question Answering across Published Arabic Benchmark Versions

R3 · 13 December 2026 · Applied Sciences · applsci-4725951

Open main.tex with pdfLaTeX. The local build sequence is pdfLaTeX, BibTeX, pdfLaTeX, pdfLaTeX. The supplied MDPI class and bibliography style are unchanged. The source includes the preconverted publisher logo, nine figure PDFs and all typeset tables. The class supplies draft publication fields.

The journal source dated 10 December is the comparison baseline. R3 retains five main tables and 35 appendix tables. For the current mapping use [the file index](docs/FILE_INDEX.md). The historical inventory under supplementary/ is superseded. Verified aggregates in results/round2c/ take precedence for all conformal analyses. See the [versioned companion](https://github.com/FahadGhamdi/arabic-dialect-abstention/releases/tag/v2.0.1) for draw files and the full verification workflow.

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

Compile main.tex again. From manuscript/ run `python tools/build_file_index.py main.aux` to refresh the index labels. The last plotting command depends on the full companion. Historical scripts are preserved for the original submission. The manuscript directory contains every file required for Overleaf compilation.
