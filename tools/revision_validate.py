#!/usr/bin/env python3
"""Check archived point identities, P1 displays, and budget outputs using direct test comparisons."""
from pathlib import Path
import json,math
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[1];O=R/'results/revision';spl=json.loads((R/'data/confirmatory_splits.json').read_text())
models=['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b'];vs=['MSA','EGY','KSA','MAG','SYR','UAE','ENG']
p=pd.read_csv(O/'point_checks.csv');assert len(p)==252 and p.abs_difference.max()<1e-10
p1=pd.read_csv(R/'results/confirm/P1_selective.csv')
expected=[(0,'EGY',-.09),(1,'MAG',-.21),(1,'SYR',-.16),(2,'EGY',-.10),(3,'SYR',-.18),(3,'UAE',-.06)]
cor=[]
for i,v,e in expected:
 d=p1[p1.model==models[i]].set_index('variety');x=d.loc[v,'answerable']-d.loc['MSA','answerable'];assert round(x,2)==e;cor.append({'model':models[i],'variety':v,'sample_difference':x,'two_decimal':round(x,2)})
# Direct comparison, independent of the production CDF lookup. Boundary draws span all budgets/error levels.
parts=[]
for ch in pd.read_csv(O/'equal_budget_draws.csv.gz',chunksize=200000):parts.append(ch[ch.draw.isin([0,999])])
rows=pd.concat(parts);perms=np.load(O/'resampling_indices.npz')['calibration_permutations'];errors=[]
for m in models:
 df=pd.read_csv(R/f'results/confirm_scores_{m}.csv').set_index(['key','dialect'])
 C=df.loc[pd.MultiIndex.from_product([sorted(spl['calibration']),vs])];T=df.loc[pd.MultiIndex.from_product([sorted(spl['test']),vs])]
 cs=(1-C.p_true.to_numpy()).reshape(-1,7);ts=(1-T.p_true.to_numpy()).reshape(-1,7);lp=T[['lA','lB','lC','lD']].to_numpy().reshape(-1,7,4);P=np.exp(lp-lp.max(-1,keepdims=True));P/=P.sum(-1,keepdims=True)
 for r in rows[rows.model==m].itertuples():
  k=r.budget//7; ix=perms[r.draw];j=vs.index(r.variety)
  scores=cs[ix[:r.budget],0] if r.method=='MSA_row_budget' else cs[ix[:k],0] if r.method=='MSA_matched_keys' else cs[ix[:k]].ravel() if r.method=='Pooled' else cs[ix[:k],j]
  rank=min(len(scores),math.ceil((len(scores)+1)*(1-r.alpha)))-1;q=np.partition(scores,rank)[rank]
  a=(ts[:,j]<=q).mean();b=(1-P[:,j]<=q).sum(1).mean();errors += [abs(a-r.coverage),abs(b-r.set_size)]
assert max(errors)<1e-12
mu=pd.read_csv(O/'multiplicity.csv');assert len(mu)==40
s=mu.sort_values('p_exact');raw=s.p_exact.to_numpy();holm=np.minimum(1,np.maximum.accumulate(raw*np.arange(40,0,-1)));assert np.allclose(holm,s.p_holm_40)
cal=pd.read_csv(O/'threshold_details.csv');assert len(cal)==112 and not cal.fallback.any() and (cal.extra_accepted>0).sum()==4
report={'archived_operating_values_checked':252,'max_operating_value_difference':float(p.abs_difference.max()),'P1_corrected_displays':cor,'direct_budget_values_checked':len(errors),'budget_draws_checked':[0,999],'budget_draws_total':1000,'direct_budget_max_difference':max(errors),'holm_family_size':40,'holm_rejected':mu[mu.p_holm_40<.05].groupby('metric').size().to_dict(),'threshold_selections':112,'fallbacks':0,'extra_tie_selections':4,'new_inference':False,'limitations':'Checks computations on rounded stored scores, not original inference provenance or semantic equivalence.'}
(O/'VALIDATION.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
