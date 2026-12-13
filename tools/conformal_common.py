"""Shared R2c representation and membership primitives; historical inputs read only."""
from pathlib import Path
import csv, json, math, hashlib, time, platform, subprocess, shutil, os
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/round2c'
MODELS = ['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b']
VERSIONS = ['MSA','EGY','KSA','MAG','SYR','UAE','ENG']
ALPHAS = [.05,.10,.15,.20,.25,.30,.35,.40]
SPLITS = json.loads((ROOT/'data/confirmatory_splits.json').read_text())
IDENTITY_CHECKS = 0
BEGIN = time.monotonic()

def guard(time_limit=3600):
    # Used by the Mac runner and at bounded intervals inside computations.
    if platform.system() == 'Darwin':
        if 'AC Power' not in subprocess.check_output(['pmset','-g','batt'],text=True):
            raise RuntimeError('AC_REQUIRED: stage not complete')
        import psutil
        if psutil.virtual_memory().available < 8*2**30:
            raise RuntimeError('AVAILABLE_RAM_BELOW_8_GIB')
    if shutil.disk_usage(ROOT).free < 10*2**30:
        raise RuntimeError('FREE_DISK_BELOW_10_GIB')
    workspace = ROOT.parents[2]
    for path in [ROOT/'STOP',OUT/'STOP',workspace/'STOP',workspace/'runs/STOP',workspace/'runs/pilot/STOP']:
        if path.exists():raise RuntimeError('STOP_PRESENT: '+str(path))
    if time.monotonic()-BEGIN > time_limit:
        raise RuntimeError('COMPUTATION_TIME_CAP')

def probability_vector(logs):
    logs=np.asarray(logs,dtype=np.float64)
    assert logs.shape[-1]==4 and np.isfinite(logs).all()
    p=np.exp(logs-np.logaddexp.reduce(logs,axis=-1,keepdims=True))
    assert np.allclose(p.sum(-1),1,atol=1e-14,rtol=0)
    return p

def matrix(df,keys,versions=VERSIONS):
    keys=list(keys)
    if not isinstance(df.index,pd.MultiIndex):df=df.set_index(['key','dialect'])
    sub=df.loc[pd.MultiIndex.from_product([keys,versions],names=['key','dialect'])]
    n,v=len(keys),len(versions)
    logs=sub[['lA','lB','lC','lD']].to_numpy(float).reshape(n,v,4)
    p=probability_vector(logs);answer=sub.answer.to_numpy(int).reshape(n,v)
    score=1-p
    key_score=np.take_along_axis(score,answer[...,None],axis=-1)[...,0]
    return {'keys':keys,'versions':versions,'P':p,'SO':score,'S':key_score,'answer':answer,
            'stored_S':(1-sub.p_true.to_numpy(float)).reshape(n,v),
            'correct':sub.correct.to_numpy(float).reshape(n,v),
            'pm':sub.p_max.to_numpy(float).reshape(n,v)}

def load(model,prefix='confirm_scores_',splits=SPLITS,versions=VERSIONS):
    df=pd.read_csv(ROOT/f'results/{prefix}{model}.csv',dtype={'key':str})
    assert not df.duplicated(['key','dialect']).any()
    return df,{part:matrix(df,sorted(keys),versions) for part,keys in splits.items()
               if part in ['calibration','test','router_train']}

def sets_and_coverage(a,q,indices=None):
    global IDENTITY_CHECKS
    so=a['SO'] if indices is None else a['SO'][indices]
    ans=a['answer'] if indices is None else a['answer'][indices]
    s=a['S'] if indices is None else a['S'][indices]
    q=np.broadcast_to(np.asarray(q),s.shape)
    membership=so<=q[...,None]
    covered=np.take_along_axis(membership,ans[...,None],axis=-1)[...,0]
    assert np.array_equal(covered,s<=q)
    size=membership.sum(-1)
    assert ((size>=0)&(size<=4)).all()
    assert not (covered&(size==0)).any()
    IDENTITY_CHECKS += covered.size
    return covered,size

def qhat(scores,alpha):
    x=np.asarray(scores).ravel();k=min(len(x),math.ceil((len(x)+1)*(1-alpha)))-1
    return np.partition(x,k)[k]

def ci(x):return np.nanpercentile(np.asarray(x),[2.5,97.5],axis=0)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(rel,rows):
    p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True)
    df=rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
    df.to_csv(p,index=False);return p
def read_old(rel):return pd.read_csv(ROOT/'results'/rel)
def holm(p):
    p=np.asarray(p);o=np.argsort(p);out=np.empty(len(p))
    out[o]=np.minimum(1,np.maximum.accumulate(p[o]*np.arange(len(p),0,-1)))
    return out

def stage_report(stage,extra=None):
    import resource,sys
    data={'stage':stage,'seconds':time.monotonic()-BEGIN,'membership_indicators_checked':IDENTITY_CHECKS,
          'input_manifest_sha256':sha(OUT/'INPUT_MANIFEST.json') if (OUT/'INPUT_MANIFEST.json').exists() else None,
          'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024),
          'python':sys.version,'numpy':np.__version__,'pandas':pd.__version__,'new_model_inference':False,
          'new_human_ratings':False,**(extra or {})}
    p=OUT/'run_reports'/f'{stage}.json';p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data,indent=2),flush=True)
