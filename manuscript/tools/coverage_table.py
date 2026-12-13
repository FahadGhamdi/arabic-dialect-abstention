from pathlib import Path
import csv,hashlib,json
from corrected_inputs import result_path
R=Path(__file__).resolve().parents[1];f=result_path('final_audit/own_coverage_diagnostic.csv')
rows=list(csv.DictReader(f.open()));names={'ALLaM-7B-Instruct-preview':'ALLaM','Fanar-1-9B':'Fanar','Qwen3-8B-Base':'Qwen3','gemma-2-9b':'Gemma-2-9B'}
def pdisplay(x):
    if x<.01:return r'$<0.01$'
    if x<.05:return r'$[0.01,0.05)$'
    return r'$\geq0.05$'
lines=[r'\begingroup\small\setstretch{1}\setlength{\tabcolsep}{4pt}',r'\begin{longtable}{@{}llrrrrr@{}}',r'\caption{Exploratory conditional coverage diagnostic added in the final revision audit. Corrected own-variety quantiles at nominal coverage 0.70; 1,420 test keys per row. Exact intervals are pointwise. One-sided deficit tests fix calibration and assume independent Bernoulli outcomes with a common coverage probability; Holm adjustment covers all 28 cells. Probability bands reduce display precision only; they do not repair the working-model assumptions. These are not tests of the marginal conformal guarantee.}\label{tab:coverage_diagnostic}\\',r'\toprule Model & Version & Covered & Coverage & 95\% interval & $p$ & Holm $p$ \\',r'\midrule\endfirsthead',r'\multicolumn{7}{l}{\small\itshape Table~\thetable\ (continued)}\\',r'\toprule Model & Version & Covered & Coverage & 95\% interval & $p$ & Holm $p$ \\',r'\midrule\endhead\midrule\endfoot\bottomrule\endlastfoot']
for row in rows:
    lines.append(f"{names[row['model']]} & {row['variety']} & {row['covered']} & {float(row['coverage']):.3f} & [{float(row['ci_low']):.3f}, {float(row['ci_high']):.3f}] & {pdisplay(float(row['p_deficit']))} & {pdisplay(float(row['p_holm_28']))}"+r' \\')
lines.append(r'\end{longtable}\endgroup')
out=R/'generated/coverage_diagnostic.tex';out.write_text('\n'.join(lines)+'\n')
(R/'generated/coverage_provenance.json').write_text(json.dumps({'source':str(f.relative_to(R)),'source_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'generated_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'rows':len(rows)},indent=2))
print('Generated coverage diagnostic table:',len(rows),'rows')
