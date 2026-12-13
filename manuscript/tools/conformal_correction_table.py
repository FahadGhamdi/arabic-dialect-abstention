"""Generate the concise correction comparison from verified saved outputs."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
from corrected_inputs import ROOT,result_path

folder=ROOT/'results/round2c'
manifest=json.loads((folder/'VERIFIED_OUTPUTS.json').read_text())
inputs=[folder/'P2_before_after.csv',folder/'membership_original_448.csv']
assert manifest['all_passed']
for p in inputs:
    assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['files'][str(p.relative_to(folder))]
changes=pd.read_csv(inputs[0]);audit=pd.read_csv(inputs[1])
names={'ALLaM-7B-Instruct-preview':'ALLaM','Fanar-1-9B':'Fanar','Qwen3-8B-Base':'Qwen3','gemma-2-9b':'Gemma-2-9B'}
lines=[r'\begin{table}[!htbp]\small\centering\setlength{\tabcolsep}{3pt}',
 r'\caption{Implementation correction: historical membership mismatches and the largest changes after using one reconstructed probability vector for quantiles, set membership and size. Each model has 112 historical configurations (seven versions, eight error levels and two calibration policies), evaluated on 1,420 test keys with 808 calibration keys per version. Coverage changes are percentage points; mean-size changes are numbers of options; ratios are dimensionless. Maxima cover the complete eight-level grid, not only the main target. Changes include reselected quantiles; mismatch counts hold each original quantile fixed. These are descriptive differences, with no confidence intervals or hypothesis tests.}\label{tab:conformal_correction}',
 r'\begin{tabular}{@{}lrrrr@{}}\toprule',
 r'Model & Mismatches /112 & $\max|\Delta C|$ (pp) & $\max|\Delta\mathrm{size}|$ & $\max|\Delta\mathrm{ratio}|$ \\ \midrule']
for model,name in names.items():
    a=changes[changes.model==model];b=audit[audit.model==model]
    dc=a[['cov_msathr_change','cov_ownthr_change']].abs().to_numpy().max()*100
    ds=a[['size_msathr_change','size_ownthr_change']].abs().to_numpy().max()
    dr=a.size_ratio_change.abs().max()
    lines.append(f'{name} & {int((b.mismatching_items>0).sum())} & {dc:.4f} & {ds:.6f} & {dr:.6f}'+r' \\')
lines += [r'\bottomrule\end{tabular}\end{table}']
target=ROOT/'generated/conformal_correction.tex';target.write_text('\n'.join(lines)+'\n')
(ROOT/'generated/conformal_correction_provenance.json').write_text(json.dumps({
    'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
    'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest()},indent=2)+'\n')
print('Generated correction comparison from verified outputs.')
