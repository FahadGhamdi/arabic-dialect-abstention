#!/usr/bin/env python3
"""Review-triggered, descriptive tie audit. Reads stored scores only.

Original threshold CSVs are inputs, never overwritten. Decimal arithmetic at
the stored five-decimal precision makes complete-block eligibility independent
of order within ties. No resampling, model inference or test-label selection.
"""
from pathlib import Path
from decimal import Decimal
import csv, json, hashlib, platform, sys
import numpy as np

R = Path(__file__).resolve().parents[1]
O = R / 'results/round2b'; O.mkdir(exist_ok=True)
models = ['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b']
versions = ['MSA','EGY','KSA','MAG','SYR','UAE','ENG']
targets = ['0.15','0.2','0.25','0.3']
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name, rows):
    with (O/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
spl_path=R/'data/confirmatory_splits.json'
spl=json.loads(spl_path.read_text())
old_path=R/'results/diag/D4_variety_threshold.csv'
rev_path=R/'results/revision/threshold_details.csv'
old={(r['model'],r['variety'],Decimal(r['target_risk'])):r for r in read(old_path)}
rev={(r['model'],r['variety'],Decimal(r['target'])):r for r in read(rev_path)}
inputs=[spl_path,old_path,rev_path];allrows=[];within=[];bounds=[]
def outcome(rows,tau):
    selected=[r for r in rows if Decimal(r['p_max'])>=tau]
    n=len(selected);e=sum(1-int(r['correct']) for r in selected)
    return n,e,n/len(rows),e/n if n else None
def prefix(rows,target,correct_first):
    # Controlled extreme within-tie orders, not claimed historical ordering.
    order=sorted(rows,key=lambda r:(-Decimal(r['p_max']),
        -int(r['correct']) if correct_first else int(r['correct']),r['key']))
    e=0;best=(Decimal('1.01'),0)
    for n,r in enumerate(order,1):
        e+=1-int(r['correct'])
        if Decimal(e)<=target*n:best=Decimal(r['p_max']),n
    return best
for m in models:
    path=R/f'results/confirm_scores_{m}.csv';inputs.append(path);rs=read(path)
    assert len(rs)==18424 and len({(r['key'],r['dialect']) for r in rs})==18424
    assert all(int(r['correct'])==int(r['pred']==r['answer']) for r in rs)
    for v in versions:
        cells={r['key']:r for r in rs if r['dialect']==v}
        c=[cells[k] for k in sorted(spl['calibration'])]
        t=[cells[k] for k in sorted(spl['test'])]
        assert len(c)==808 and len(t)==1420
        for target in map(Decimal,targets):
            a=old[m,v,target];b=rev[m,v,target];tau=Decimal(a['tau_v'])
            cal_n,cal_e,_,cal_r=outcome(c,tau);tn,te,tf,tr=outcome(t,tau)
            assert abs(tf-float(a['answered_v_thr']))<1e-12
            assert abs(tr-float(a['realised_risk_v_thr']))<1e-12
            cf,kcf=prefix(c,target,True);ef,kef=prefix(c,target,False)
            assert tau in [cf,ef] or min(cf,ef)<=tau<=max(cf,ef)
            blocks={}
            for r in c:
                p=Decimal(r['p_max']);n,e=blocks.get(p,(0,0))
                blocks[p]=(n+1,e+1-int(r['correct']))
            n=e=0;block_tau=Decimal('1.01')
            for p in sorted(blocks,reverse=True):
                bn,be=blocks[p];n+=bn;e+=be
                if Decimal(e)<=target*n:block_tau=p
            bn,be,_,br=outcome(c,block_tau);bnt,bte,btf,btr=outcome(t,block_tau)
            assert bn==0 or Decimal(be)<=target*bn
            p=np.asarray([float(r['p_max']) for r in c]);correct=np.asarray([int(r['correct']) for r in c])
            o=np.argsort(-p);risk=np.cumsum(1-correct[o])/np.arange(1,len(c)+1)
            good=np.flatnonzero(risk<=float(target));kn=int(good[-1]+1) if len(good) else 0
            nt=float(p[o[kn-1]]) if kn else 1.01
            row=dict(model=m,variety=v,target=float(target),original_tau=str(tau),
                revision_tau=b['tau'],current_default_sort_tau=nt,
                original_calibration_n=cal_n,original_calibration_errors=cal_e,original_calibration_risk=cal_r,
                original_test_n=tn,original_test_errors=te,original_test_fraction=tf,original_test_risk=tr,
                block_tau=str(block_tau),block_calibration_n=bn,block_calibration_errors=be,block_calibration_risk=br,
                block_test_n=bnt,block_test_errors=bte,block_test_fraction=btf,block_test_risk=btr,
                fraction_difference=btf-tf,risk_difference=btr-tr if btr is not None else None,
                changed=block_tau!=tau,original_above_target=Decimal(cal_e)>target*cal_n,
                correct_first_tau=str(cf),errors_first_tau=str(ef))
            allrows.append(row)
            if tau!=Decimal(b['tau']):
                within.append(dict(model=m,variety=v,target=float(target),original_tau=str(tau),revision_tau=b['tau'],correct_first_tau=str(cf),errors_first_tau=str(ef)))
            if Decimal(cal_e)>target*cal_n:
                # Number of admissible partial-boundary prefixes under each
                # extreme order: a possible reconstruction, not original proof.
                bounds.append(dict(model=m,variety=v,target=float(target),original_tau=str(tau),accepted_n=cal_n,errors=cal_e,calibration_risk=cal_r,correct_first_prefix_n=kcf,errors_first_prefix_n=kef))
write('tie_audit_all_112',allrows);write('threshold_reconciliation',within)
write('original_boundary_exceedances',bounds)
changed=[r for r in allrows if r['changed']];write('tie_block_sensitivity',changed)
assert len(allrows)==112 and len(within)==3 and len(bounds)==5 and len(changed)==5
assert all(r['variety']!='MSA' for r in changed)
report={'scope':'Exploratory, review-triggered comparison of original thresholds, archived revision reconstruction, and complete-tie-block sensitivity. No inference or new uncertainty calculation.',
 'cells':112,'calibration_keys':808,'test_keys':1420,'threshold_discrepancies':len(within),
 'original_boundary_exceedances':len(bounds),'revision_boundary_extra_cases':sum(int(r['extra_accepted'])>0 for r in rev.values()),
 'block_changed_cells':len(changed),'msa_changed_cells':0,
 'current_default_sort_matches_original':sum(float(r['original_tau'])==r['current_default_sort_tau'] for r in allrows),
 'max_test_fraction_change':max(abs(r['fraction_difference']) for r in changed),
 'max_test_risk_change':max(abs(r['risk_difference']) for r in changed),
 'historical_within_tie_order':'Not recoverable from the archived threshold values alone; extreme-order comparison establishes sensitivity, not the exact historical order.',
 'environment':{'python':sys.version,'numpy':np.__version__,'machine':platform.machine()},
 'inputs':{str(p.relative_to(R)):sha(p) for p in inputs},
 'outputs':{p.name:sha(p) for p in O.glob('*.csv')}}
(O/'TIE_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ['inputs','outputs','environment']},indent=2))
