"""Exploratory conditional coverage diagnostic; see FINAL_AUDIT_PROTOCOL.txt."""
from pathlib import Path
import hashlib,json,math,sys
import numpy as np
import pandas as pd
from scipy.stats import binomtest,binom

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/final_audit';OUT.mkdir(exist_ok=True)
split=json.loads((ROOT/'data/confirmatory_splits.json').read_text())
models=['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b']
versions=['MSA','EGY','KSA','MAG','SYR','UAE','ENG']
archived=pd.read_csv(ROOT/'results/confirm/P2_conformal.csv')
rows=[];inputs=[ROOT/'data/confirmatory_splits.json',ROOT/'results/confirm/P2_conformal.csv',ROOT/'docs/FINAL_AUDIT_PROTOCOL.txt',Path(__file__)]
for model in models:
    f=ROOT/f'results/confirm_scores_{model}.csv';inputs.append(f)
    scores=pd.read_csv(f)
    assert not scores.duplicated(['key','dialect']).any()
    for version in versions:
        d=scores[scores.dialect==version].set_index('key')
        cal=1-d.loc[sorted(split['calibration']),'p_true'].to_numpy()
        test=1-d.loc[sorted(split['test']),'p_true'].to_numpy()
        rank=math.ceil((len(cal)+1)*.7);q=np.sort(cal)[rank-1]
        n=len(test);k=int((test<=q).sum());coverage=k/n
        record=archived[(archived.model==model)&(archived.variety==version)&np.isclose(archived.alpha,.3)].iloc[0]
        assert abs(coverage-record.cov_ownthr)<1e-14
        result=binomtest(k,n,.7,alternative='less')
        ci=binomtest(k,n,.7,alternative='two-sided').proportion_ci(.95,method='exact')
        # CDF and direct PMF sum provide independent numerical checks of the one-sided tail.
        tail=float(binom.cdf(k,n,.7));pmfs=float(binom.pmf(np.arange(k+1),n,.7).sum())
        assert abs(result.pvalue-tail)<1e-14 and abs(tail-pmfs)<1e-11
        rows.append(dict(model=model,variety=version,calibration_n=len(cal),rank=rank,quantile=q,calibration_boundary_ties=int((cal==q).sum()),test_n=n,covered=k,coverage=coverage,nominal=.7,deficit=.7-coverage,ci_low=ci.low,ci_high=ci.high,p_deficit=result.pvalue,archived_difference=coverage-record.cov_ownthr))
df=pd.DataFrame(rows);order=np.argsort(df.p_deficit.to_numpy());adj=np.empty(len(df));running=0.
for rank,i in enumerate(order):running=max(running,(len(df)-rank)*df.p_deficit.iloc[i]);adj[i]=min(1,running)
df['p_holm_28']=adj;df.to_csv(OUT/'own_coverage_diagnostic.csv',index=False)
report={'scope':'Exploratory conditional binomial working model; no inference about the unconditional conformal guarantee or cause of shortfall.','cells':len(df),'archived_values_match':bool((df.archived_difference.abs()<1e-14).all()),'direct_tail_checks_pass':True,'holm_family':28,'holm_deficits_below_005':int((df.p_holm_28<.05).sum()),'python':sys.version,'new_inference':False,'new_human_ratings':False,'sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}}
(OUT/'COVERAGE_CHECK.json').write_text(json.dumps(report,indent=2))
print(df[['model','variety','covered','coverage','ci_low','ci_high','p_deficit','p_holm_28']].to_string(index=False))
