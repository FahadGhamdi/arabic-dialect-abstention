#!/usr/bin/env python3
"""Protocol 11: stored-score revision analyses. No text, tokenizers, or model loading.
Run: python tools/revision_analyze.py (from any directory).
Outputs are separate from the unchanged historical result grids.
"""
from pathlib import Path
import json, math, hashlib, platform, sys, time
import numpy as np
import pandas as pd
import scipy
from scipy.stats import binomtest, rankdata

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/revision'; OUT.mkdir(exist_ok=True)
MODELS=['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b']
V=['MSA','EGY','KSA','MAG','SYR','UAE','ENG']; DIA=V[1:6]
SPL=json.loads((ROOT/'data/confirmatory_splits.json').read_text())
GROUPS={
 'Humanities':'high_school_us_history high_school_world_history international_law moral_scenarios philosophy prehistory professional_law world_religions'.split(),
 'STEM':'abstract_algebra anatomy astronomy college_computer_science conceptual_physics elementary_mathematics high_school_chemistry'.split(),
 'Social sciences':'high_school_geography high_school_macroeconomics high_school_psychology professional_psychology public_relations security_studies sociology us_foreign_policy'.split(),
 'Other':'business_ethics clinical_knowledge college_medicine global_facts human_aging management marketing nutrition virology'.split()}
G={d:g for g,ds in GROUPS.items() for d in ds}

def qhat(s,a):
    s=np.sort(np.asarray(s)); return s[min(len(s),math.ceil((len(s)+1)*(1-a)))-1]
def threshold(p,c,target):
    order=np.argsort(-p); risks=np.cumsum(1-c[order])/np.arange(1,len(p)+1)
    ok=np.flatnonzero(risks<=target); k=int(ok[-1]+1) if len(ok) else 0
    tau=float(p[order[k-1]]) if k else 1.01
    keep=p>=tau
    return tau,k,keep,float(risks[k-1]) if k else np.nan
def auc(y,p):
    n1=y.sum(); n0=len(y)-n1
    return (rankdata(p)[y.astype(bool)].sum()-n1*(n1+1)/2)/(n1*n0) if n1*n0 else np.nan
def interval(a):return np.nanpercentile(a,[2.5,97.5])
def arrays(df,part):
    keys=sorted(SPL[part]); sub=df.set_index(['key','dialect'])
    ix=pd.MultiIndex.from_product([keys,V],names=['key','dialect']); sub=sub.loc[ix]
    n=len(keys); L=sub[['lA','lB','lC','lD']].to_numpy().reshape(n,7,4)
    P=np.exp(L-np.logaddexp.reduce(L,-1,keepdims=True))
    return {'keys':keys,'correct':sub.correct.to_numpy().reshape(n,7),
            'pm':sub.p_max.to_numpy().reshape(n,7),'s':1-sub.p_true.to_numpy().reshape(n,7),
            'P':P,'so':1-P}
def risk(c,acc):return float((1-c[acc]).mean()) if acc.any() else np.nan
def rowvals(T,ta,q):
    ac=T['pm']>=ta; cv=T['s']<=q
    return np.stack([T['correct'].mean(0),np.array([auc(T['correct'][:,j],T['pm'][:,j]) for j in range(7)]),
                     ac.mean(0),np.array([risk(T['correct'][:,j],ac[:,j]) for j in range(7)]),cv.mean(0)],axis=1)
def p1(p,c,t):
    o=np.argsort(-p); r=np.cumsum(1-c[o])/np.arange(1,len(c)+1); good=np.flatnonzero(r<=t)
    return (good[-1]+1)/len(c) if len(good) else 0.
def save(name,rows):pd.DataFrame(rows).to_csv(OUT/(name+'.csv'),index=False)

def main():
    began=time.time(); checks=[]; english=[]; absolute=[]; domain=[]; sharp=[]; ties=[]; multi=[]; costs=[]; budgets=[]; budget_reps=[]
    n=len(SPL['test']); nc=len(SPL['calibration'])
    bs=np.random.default_rng(2026120401).integers(0,n,(2000,n))
    permutations=np.array([np.random.default_rng(2026120402+i).permutation(nc) for i in range(1000)])
    # Record the exact selections. A deterministic seed per draw supports partial reruns without changing other draws.
    np.savez_compressed(OUT/'resampling_indices.npz',test_bootstrap=bs,calibration_permutations=permutations)
    old4=pd.read_csv(ROOT/'results/confirm/S4_operational_selective.csv')
    old2=pd.read_csv(ROOT/'results/confirm/P2_conformal.csv'); old1=pd.read_csv(ROOT/'results/confirm/P1_selective.csv')
    oldd=pd.read_csv(ROOT/'results/diag/D4_variety_threshold.csv')
    for m in MODELS:
        print('Analyzing',m,flush=True)
        df=pd.read_csv(ROOT/f'results/confirm_scores_{m}.csv')
        assert not df.duplicated(['key','dialect']).any()
        C=arrays(df,'calibration'); T=arrays(df,'test')
        tau,_,_,_=threshold(C['pm'][:,0],C['correct'][:,0],.2); q=qhat(C['s'][:,0],.3)
        accept=T['pm']>=tau; cover=T['s']<=q
        vals=rowvals(T,tau,q)
        mets=['accuracy','auroc','answered_fraction','selective_risk','conformal_coverage']
        boot=np.empty((2000,7,5))
        for b,s in enumerate(bs):boot[b]=rowvals({k:v[s] for k,v in T.items() if k!='keys'},tau,q)
        for j,v in enumerate(V):
            for k,met in enumerate(mets):
                lo,hi=interval(boot[:,j,k]); absolute.append(dict(model=m,variety=v,metric=met,value=vals[j,k],lo=lo,hi=hi))
                if j:
                    lo,hi=interval(boot[:,j,k]-boot[:,0,k]); english.append(dict(model=m,variety=v,reference='MSA',metric=met,difference=vals[j,k]-vals[0,k],lo=lo,hi=hi))
        for j,v in enumerate(V):
            rr=old4[(old4.model==m)&(old4.variety==v)&np.isclose(old4.target_risk,.2)].iloc[0]
            p2r=old2[(old2.model==m)&(old2.variety==v)&np.isclose(old2.alpha,.3)].iloc[0]
            tt=np.argsort(-T['pm'][:,0]); tr=(1-T['correct'][tt[:math.ceil(.5*n)],0]).mean()
            ap1=p1(T['pm'][:,j],T['correct'][:,j],tr); p1r=old1[(old1.model==m)&(old1.variety==v)].iloc[0]
            qo=qhat(C['s'][:,j],.3); owncov=(T['s'][:,j]<=qo).mean(); ownsize=(T['so'][:,j]<=qo).sum(1).mean()
            for met,a,b in [('S4 tau',tau,rr.tau),('S4 answered',accept[:,j].mean(),rr.answered),('S4 risk',risk(T['correct'][:,j],accept[:,j]),rr.realised_risk),('P1 answerable',ap1,p1r.answerable),('P2 coverage',cover[:,j].mean(),p2r.cov_msathr),('P2 own coverage',owncov,p2r.cov_ownthr),('P2 own size',ownsize,p2r.size_ownthr)]:
                checks.append(dict(model=m,variety=v,metric=met,recomputed=float(a),archived=float(b),abs_difference=abs(float(a-b))))
            ta,_,_,_=threshold(C['pm'][:,j],C['correct'][:,j],.2); ar=T['pm'][:,j]>=ta
            dr=oldd[(oldd.model==m)&(oldd.variety==v)&np.isclose(oldd.target_risk,.2)].iloc[0]
            for met,a,b in [('D4 answered',ar.mean(),dr.answered_v_thr),('D4 risk',risk(T['correct'][:,j],ar),dr.realised_risk_v_thr)]:
                checks.append(dict(model=m,variety=v,metric=met,recomputed=float(a),archived=float(b),abs_difference=abs(float(a-b))))
            if v in DIA:
                for met,mat in [('answered_fraction',accept),('conformal_coverage',cover)]:
                    a,b=mat[:,j],mat[:,0]; plus=int((a&~b).sum()); minus=int((~a&b).sum()); nt=plus+minus
                    p=binomtest(plus,nt,.5).pvalue if nt else 1.
                    multi.append(dict(model=m,variety=v,metric=met,difference=float(a.mean()-b.mean()),discordant_positive=plus,discordant_negative=minus,p_exact=p))
            for target in [.15,.2,.25,.3]:
                ta,k,ke,rpre=threshold(C['pm'][:,j],C['correct'][:,j],target)
                ties.append(dict(model=m,variety=v,target=target,tau=ta,prefix_n=k,accepted_n=int(ke.sum()),boundary_ties=int((C['pm'][:,j]==ta).sum()),extra_accepted=int(ke.sum()-k),prefix_risk=rpre,threshold_risk=risk(C['correct'][:,j],ke),fallback=k==0))
        for g in GROUPS:
            idx=np.array([i for i,key in enumerate(T['keys']) if G[key.split('|')[0]]==g]); ng=len(idx)
            rng=np.random.default_rng(2026120403+list(GROUPS).index(g)); bb=idx[rng.integers(0,ng,(2000,ng))]
            for j,v in enumerate(V[1:6],1):
                for met,mat in [('accuracy',T['correct']),('answered_fraction',accept.astype(int))]:
                    d=mat[:,j]-mat[:,0]; lo,hi=interval(d[bb].mean(1))
                    domain.append(dict(model=m,variety=v,discipline=g,n=ng,metric=met,difference=d[idx].mean(),lo=lo,hi=hi))
        p=T['P'][:,0]; pm=T['pm'][:,0]
        sharp.append(dict(model=m,mean_confidence=pm.mean(),median_confidence=np.median(pm),fraction_above_090=(pm>.9).mean(),mean_entropy_nats=(-(p*np.log(p)).sum(1)).mean(),accuracy=T['correct'][:,0].mean()))
        # CDF lookup makes repeated-calibration computations cheap and exactly equivalent to direct test comparisons.
        sc=[np.sort(T['s'][:,j]) for j in range(7)]; so=[np.sort(T['so'][:,j].ravel()) for j in range(7)]
        for B in [175,350,700]:
            K=B//7
            for alpha in [.1,.15,.2,.25,.3,.35,.4]:
                records={k:[] for k in ['MSA_row_budget','MSA_matched_keys','Pooled','Oracle']}
                for draw,perm in enumerate(permutations):
                    chosen=perm[:K]; qp=qhat(C['s'][chosen].ravel(),alpha)
                    qm=qhat(C['s'][perm[:B],0],alpha); qk=qhat(C['s'][chosen,0],alpha)
                    qs={'MSA_row_budget':np.repeat(qm,7),'MSA_matched_keys':np.repeat(qk,7),'Pooled':np.repeat(qp,7),'Oracle':np.array([qhat(C['s'][chosen,j],alpha) for j in range(7)])}
                    for method,qq in qs.items():
                        a=np.array([[np.searchsorted(sc[j],qq[j],side='right')/n,np.searchsorted(so[j],qq[j],side='right')/n] for j in range(7)])
                        records[method].append(a)
                        # All draw-level outputs retained; compressed CSV created below.
                        for j,v in enumerate(V):budget_reps.append((m,B,alpha,draw,method,v,float(a[j,0]),float(a[j,1])))
                for method,rs in records.items():
                    arr=np.array(rs)
                    for j,v in list(enumerate(V))+[(-1,'DIALECT_MACRO')]:
                        a=arr[:,1:6].mean(1) if j==-1 else arr[:,j]
                        lo,hi=np.percentile(a,[2.5,97.5],axis=0)
                        budgets.append(dict(model=m,budget=B,alpha=alpha,method=method,variety=v,rows=K if method=='MSA_matched_keys' else B,distinct_keys=B if method=='MSA_row_budget' else K,coverage=a[:,0].mean(),coverage_draw_lo=lo[0],coverage_draw_hi=hi[0],set_size=a[:,1].mean(),size_draw_lo=lo[1],size_draw_hi=hi[1]))
        # n_tok is recorded attention_mask.sum AFTER truncation, excludes padding. n_new excludes pad/eos id as implemented historically.
        for stage,fn in [('main',f'confirm_scores_{m}.csv'),('rotation',f'robust_scores_{m}.csv'),('aradice',f'aradice_scores_{m}.csv'),('development',f'scores_{m}.csv')]:
            f=ROOT/'results'/fn
            dd=pd.read_csv(f)
            costs.append(dict(model=m,stage=stage,records=len(dd),input_tokens=int(dd.n_tok.sum()) if 'n_tok' in dd else None,output_tokens=0,token_definition='non-padding input after truncation; forward scoring, no generated continuation'))
        dd=pd.read_csv(ROOT/f'results/robust_gen_{m}.csv')
        for cond,part in dd.groupby('cond'):
            costs.append(dict(model=m,stage=cond,records=len(part),input_tokens=None,output_tokens=int(part.n_new.sum()),token_definition='recorded n_new excludes pad_token_id; excludes EOS when pad equals EOS; not billed or all decoding steps'))
    mult=pd.DataFrame(multi); order=np.argsort(mult.p_exact.to_numpy()); adjusted=np.empty(len(mult)); running=0.
    for rank,i in enumerate(order):running=max(running,(len(mult)-rank)*mult.p_exact.iloc[i]); adjusted[i]=min(1,running)
    mult['p_holm_40']=adjusted; mult.to_csv(OUT/'multiplicity.csv',index=False)
    for name,rows in [('english_contrasts',english),('version_operating_points',absolute),('discipline',domain),('sharpness',sharp),('threshold_details',ties),('compute_accounting',costs),('equal_budget',budgets),('point_checks',checks)]:save(name,rows)
    pd.DataFrame(budget_reps,columns=['model','budget','alpha','draw','method','variety','coverage','set_size']).to_csv(OUT/'equal_budget_draws.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    (OUT/'domain_mapping.json').write_text(json.dumps({'source':'https://aclanthology.org/2026.lrec-1.251.pdf, Section 3','groups':GROUPS},indent=2))
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'tools/revision_analyze.py',ROOT/'docs/REVISION_PROTOCOL_11.txt',ROOT/'data/confirmatory_splits.json']+[ROOT/f'results/confirm_scores_{m}.csv' for m in MODELS]}
    c=pd.DataFrame(checks)
    report={'python':sys.version,'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__,'platform':platform.platform(),'seconds':time.time()-began,'new_model_calls':0,'human_ratings_added':0,'checks':len(c),'max_point_difference':float(c.abs_difference.max()),'point_checks_pass':bool((c.abs_difference<1e-10).all()),'holm_rejected':mult[mult.p_holm_40<.05].groupby('metric').size().to_dict(),'hashes':hashes}
    (OUT/'RUN_REPORT.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2),flush=True)
    assert report['point_checks_pass'], 'Unexpected primary point discrepancy; inspect point_checks.csv before writing claims.'

if __name__=='__main__':main()
