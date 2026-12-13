#!/usr/bin/env python3
"""Summarise observed discrepancies in archived comparisons; no inference rerun.

Input-representation comparisons are not errors against full precision. The
cross-environment comparison is a separate historical rerun, not the same test.
"""
from pathlib import Path
import json, hashlib
import pandas as pd
R=Path(__file__).resolve().parents[1]
O=R/'results/round2';O.mkdir(exist_ok=True)
rows=[];inputs=[]
def read(p):
    inputs.append(p);return pd.read_csv(R/p)
def add(label,target,n,metric,value,kind):
    rows.append(dict(comparison=kind,endpoint=label,target=target,cells=n,
                     metric=metric,max_absolute_difference=float(value)))
for name,orig,keys,mapping in [
    ('P1','P1_selective',['model','variety'],{'t50':'msa_matched_risk','answerable':'answerable'}),
    ('S4','S4_operational_selective',['model','variety','target_risk'],{'tau':'tau','answered':'answered','realised_risk':'realised_risk'}),
    ('P2','P2_conformal',['model','variety','alpha'],{'cov_msathr':'cov_msathr','size_msathr':'size_msathr','cov_ownthr':'cov_ownthr','size_ownthr':'size_ownthr','size_ratio':'size_ratio'})]:
    a=read(f'results/indep_check/{name}_indep.csv');b=read(f'results/confirm/{orig}.csv')
    d=a.merge(b,on=keys,suffixes=('_indep','_stored'),validate='one_to_one')
    assert len(d)==len(a)
    for target,sub in (d.groupby(keys[-1]) if name!='P1' else [('MSA risk at half answered',d)]):
        for m,n in mapping.items():
            x=m+'_indep' if m in b and m not in keys else m
            y=n+'_stored' if n in a and n not in keys else n
            add(name,str(target),len(sub),m,(sub[x]-sub[y]).abs().max(),'stored probabilities versus reconstructed rounded logits')
p='docs/STATISTICS_COMPARISON.json';inputs.append(p)
for row in json.loads((R/p).read_text()):
    for metric,val in row['different_columns'].items():
        add(row['file'],'all archived targets',row['rows'],metric,val,'historical cross-environment rerun')
pd.DataFrame(rows).to_csv(O/'precision_comparisons.csv',index=False)
(O/'PRECISION_PROVENANCE.json').write_text(json.dumps({
    'scope':'observed maxima over archived comparisons, not a bound against unavailable full precision',
    'inputs':{p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in inputs},
    'rows':len(rows)},indent=2)+'\n')
print('Summarised',len(rows),'endpoint/metric comparisons.')
