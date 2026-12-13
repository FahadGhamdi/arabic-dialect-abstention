"""Round-two archived-input checks; no model inference or dataset text access.

Exploratory screen decomposition and verification of recorded numerical claims.
All source scores/ratings remain unchanged. Run on AC under the project guard.
"""
from pathlib import Path
import csv,json,hashlib,math
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[1];O=R/'results/round2';O.mkdir(exist_ok=True)
ratings=pd.read_csv(R/'results/audit_recomputed/ratings_session1_400.csv')
keys=json.loads((R/'audit/audit_keys.json').read_text())
assert len(ratings)==400 and ratings.key.nunique()==80 and not ratings.duplicated(['key','dialect']).any()
assert set(ratings[ratings.source=='development'].key)==set(keys['pilot_sample']['keys'])
assert set(ratings[ratings.source=='test'].key)==set(keys['confirmatory_test_sample']['keys'])
flags=[]
for src in ['development','test','all']:
 for version in ['all','MAG','SYR','EGY','KSA','UAE']:
  d=ratings if src=='all' else ratings[ratings.source==src]
  if version!='all':d=d[d.dialect==version]
  q1=d.Q1.eq('no');q2=d.Q2.eq('no')
  flags.append(dict(source=src,version=version,keys=d.key.nunique(),pairs=len(d),meaning_only=int((q1&~q2).sum()),answer_only=int((~q1&q2).sum()),both=int((q1&q2).sum()),composite=int((q1|q2).sum()),composite_rate=float((q1|q2).mean()),answer_no=int(q2.sum()),answer_unsure=int(d.Q2.eq('unsure').sum())))
pd.DataFrame(flags).to_csv(O/'screen_decomposition.csv',index=False)
split=json.loads((R/'data/confirmatory_splits.json').read_text());tk=sorted(split['test']);ck=sorted(split['calibration']);assert len(tk)==1420 and len(ck)==808
models=['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b'];vs=['MSA','EGY','SYR','KSA','UAE','MAG','ENG']
checks=[]
s4=pd.read_csv(R/'results/confirm/S4_operational_selective.csv');p1=pd.read_csv(R/'results/confirm/P1_selective.csv');p2=pd.read_csv(R/'results/confirm/P2_conformal.csv');d4=pd.read_csv(R/'results/diag/D4_variety_threshold.csv')
def check(m,v,name,x,y):
 diff=abs(float(x)-float(y));assert diff<1e-12,(m,v,name,x,y)
 checks.append(dict(model=m,version=v,metric=name,recomputed=float(x),archived=float(y),absolute_difference=diff))
for m in models:
 data=pd.read_csv(R/f'results/confirm_scores_{m}.csv').set_index(['dialect','key'])
 c=data.loc[pd.MultiIndex.from_product([vs,ck])];t=data.loc[pd.MultiIndex.from_product([vs,tk])]
 tau=float(s4[(s4.model==m)&(s4.variety=='MSA')&np.isclose(s4.target_risk,.2)].tau.iloc[0])
 def quant(v):
  x=1-c.loc[v].p_true.to_numpy();return np.sort(x)[math.ceil((len(x)+1)*.7)-1]
 qm=quant('MSA')
 ref=t.loc['MSA'];o=np.argsort(-ref.p_max.to_numpy());n=len(ref)
 ref_risk=float((1-ref.correct.to_numpy()[o[:math.ceil(n*.5)]]).mean())
 for v in vs:
  x=t.loc[v];r=s4[(s4.model==m)&(s4.variety==v)&np.isclose(s4.target_risk,.2)].iloc[0]
  a=x.p_max>=tau;check(m,v,'transferred_answered',a.mean(),r.answered);check(m,v,'transferred_risk',1-x.loc[a].correct.mean(),r.realised_risk)
  r=p2[(p2.model==m)&(p2.variety==v)&np.isclose(p2.alpha,.3)].iloc[0]
  check(m,v,'MSA_quantile_coverage',((1-x.p_true)<=qm).mean(),r.cov_msathr)
  check(m,v,'own_quantile_coverage',((1-x.p_true)<=quant(v)).mean(),r.cov_ownthr)
  lp=x[['lA','lB','lC','lD']].to_numpy();pr=np.exp(lp-np.logaddexp.reduce(lp,axis=1,keepdims=True))
  check(m,v,'own_set_size',((1-pr)<=quant(v)).sum(1).mean(),r.size_ownthr)
  pp=p1[(p1.model==m)&(p1.variety==v)].iloc[0]
  check(m,v,'P1_reference_risk',ref_risk,pp.msa_matched_risk)
  order=np.argsort(-x.p_max.to_numpy());cum=np.cumsum(1-x.correct.to_numpy()[order])/np.arange(1,n+1);valid=np.flatnonzero(cum<=ref_risk)
  check(m,v,'P1_answerable',(valid[-1]+1)/n if len(valid) else 0,pp.answerable)
  r=d4[(d4.model==m)&(d4.variety==v)&np.isclose(d4.target_risk,.2)].iloc[0]
  a=x.p_max>=r.tau_v;check(m,v,'own_answered',a.mean(),r.answered_v_thr);check(m,v,'own_risk',1-x.loc[a].correct.mean(),r.realised_risk_v_thr)
pd.DataFrame(checks).to_csv(O/'direct_operating_checks.csv',index=False)
risk=pd.read_csv(R/'results/supp/S101_risk_diff.csv')
special=risk[(risk.model=='gemma-2-9b')&(risk.variety=='SYR')].iloc[0]
assert special.d_risk_rs_lo<0<special.d_risk_rs_hi
q=risk[(risk.model=='Qwen3-8B-Base')&(risk.variety=='KSA')].iloc[0];assert q.risk>.2
check_report={'date':'2026-12-09','direct_operating_values':len(checks),'max_absolute_difference':max(a['absolute_difference'] for a in checks),'screen_rows':len(ratings),'screen_keys':ratings.key.nunique(),'screen_decomposition':[x for x in flags if x['version']=='all'],'Gemma_SYR_double_interval':[float(special.d_risk_rs_lo),float(special.d_risk_rs_hi)],'Qwen3_KSA_risk':float(q.risk),'new_model_calls':0,'new_human_ratings':0,'scope':'Checks stored inputs and arithmetic, not original inference or semantic equivalence.'}
(O/'ROUND2_CHECK.json').write_text(json.dumps(check_report,indent=2))
print(json.dumps(check_report,indent=2))
