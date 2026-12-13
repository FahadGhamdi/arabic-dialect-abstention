"""Reconstruct both archived fixed-calibration risk intervals at the 0.20 target.

The original scoring analysis advanced one NumPy stream across checkpoints.
Addendum 10 restarted its stream at each checkpoint. Follow both schedules,
leaving all inputs and all reported results untouched.
"""
import csv
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/'results'
DIALECTS = ['MAG','SYR','EGY','KSA','UAE']

def read(file):
    with file.open(newline='',encoding='utf-8') as f:
        return list(csv.DictReader(f))

def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    split=json.loads((ROOT/'data/confirmatory_splits.json').read_text())
    keys=sorted(split['test'])
    n=len(keys)
    nc=len(split['calibration'])
    assert (n,nc)==(1420,808)
    primary={(r['model'],r['variety']):r for r in read(RESULTS/'confirm/S4_operational_selective.csv') if float(r['target_risk'])==.20}
    addendum={(r['model'],r['variety']):r for r in read(RESULTS/'supp/S101_risk_diff.csv')}
    assert len(primary)==28 and primary.keys()==addendum.keys()
    counts=[0,0]
    rng=np.random.default_rng(0)
    changes=[]
    for file in sorted(RESULTS.glob('confirm_scores_*.csv')):
        tag=file.stem.removeprefix('confirm_scores_')
        obs={}
        for row in read(file):
            obs.setdefault((row['dialect'],row['key']),row)
        a=rng.integers(0,n,(2000,n))
        b=np.random.default_rng(0).integers(0,n,(2000,n))
        for v in DIALECTS:
            i=(tag,v)
            x,y=primary[i],addendum[i]
            threshold=float(x['tau'])
            assert threshold==float(y['tau'])
            kept=np.array([float(obs[v,k]['p_max'])>=threshold for k in keys])
            wrong=np.array([int(obs[v,k]['correct'])==0 for k in keys]) & kept
            risk=wrong.sum()/kept.sum()
            assert abs(risk-float(x['realised_risk']))<1e-12
            assert abs(risk-float(y['risk']))<1e-12
            lower=[]
            for j,(idx,record) in enumerate([(a,x),(b,y)]):
                rates=wrong[idx].sum(axis=1)/kept[idx].sum(axis=1)
                lo,hi=np.percentile(rates,[2.5,97.5])
                assert abs(lo-float(record['risk_lo']))<1e-12 and abs(hi-float(record['risk_hi']))<1e-12,(i,j,lo,hi)
                lower.append(float(lo))
                counts[j]+=int(lo>.2)
            if (lower[0]>.2)!=(lower[1]>.2):
                changes.append([tag,v,float(risk),*lower])
        # Consume the S1 subsampling draws between original checkpoint analyses.
        for _ in range(7):
            for k in (25,50,100,150,200,250,400):
                for _ in range(500):
                    rng.choice(nc,k,replace=False)
    assert counts==[6,5] and len(changes)==1
    assert changes[0][:2]==['Qwen3-8B-Base','MAG']
    assert [round(v,4) for v in changes[0][2:]]==[.2356,.2008,.1992]
    print(json.dumps({'cells':20,'fixed_intervals_verified':40,'above_target_figure1_and_addendum10':counts,
                      'model_version_risk_lower_figure1_lower_addendum10':changes},indent=2))

if __name__=='__main__':
    main()
