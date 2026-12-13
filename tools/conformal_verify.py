"""Independent accounting checks on corrected sets and saved resampling outputs.

Uses the declared float64 normalisation, but does not import the production
matrix, quantile, membership, interval or Holm implementations. Historical
non-conformal fields and inputs are checked separately. Requires AC on this Mac.
"""
from pathlib import Path
import json,math,hashlib
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from conformal_common import ROOT,OUT,MODELS,VERSIONS,ALPHAS,SPLITS,guard,stage_report

CHECKS=[]
def check(name,condition,detail=None):
    CHECKS.append(dict(name=name,passed=bool(condition),detail=detail))
    if not condition:raise AssertionError(name+': '+str(detail))
def close(a,b):return np.allclose(np.asarray(a,float),np.asarray(b,float),rtol=0,atol=2e-12,equal_nan=True)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def quantile(a,alpha):
    a=np.sort(np.asarray(a).reshape(-1));return a[min(len(a),math.ceil((len(a)+1)*(1-alpha)))-1]
def adjusted(p):
    p=list(map(float,p));order=sorted(range(len(p)),key=p.__getitem__);out=[0.]*len(p);prev=0.
    for rank,k in enumerate(order):prev=max(prev,min(1.,(len(p)-rank)*p[k]));out[k]=prev
    return out
def independently_read(model):
    data=pd.read_csv(ROOT/f'results/confirm_scores_{model}.csv',dtype={'key':str}).set_index(['key','dialect'])
    result={}
    for part in ['calibration','test']:
        keys=sorted(SPLITS[part]);partdata=data.loc[pd.MultiIndex.from_product([keys,VERSIONS])]
        logs=partdata[['lA','lB','lC','lD']].to_numpy(float).reshape(len(keys),7,4)
        # Same declared floating-point representation, independent indexing and
        # enumeration of the resulting Boolean sets below.
        scores=1-np.exp(logs-np.logaddexp.reduce(logs,axis=2,keepdims=True))
        answers=partdata.answer.to_numpy(int).reshape(len(keys),7)
        indexed=np.stack([scores[np.arange(len(keys)),j,answers[:,j]] for j in range(7)],axis=1)
        result[part]=(scores,answers,indexed)
    return result
def membership(scores,answers,q):
    q=np.broadcast_to(np.asarray(q),(scores.shape[0],7))
    boolean=scores<=q[:,:,None]
    covered=np.stack([boolean[np.arange(len(scores)),j,answers[:,j]] for j in range(7)],axis=1)
    return covered,boolean.sum(2)
def invariant_columns(rel,changed):
    old=pd.read_csv(ROOT/'results'/rel);new=pd.read_csv(OUT/rel)
    stable=[k for k in old if k not in changed]
    check('rows preserved: '+rel,len(old)==len(new))
    for k in stable:
        if pd.api.types.is_numeric_dtype(old[k]):ok=close(old[k],new[k])
        else:ok=old[k].fillna('<NA>').equals(new[k].fillna('<NA>'))
        check('unchanged '+rel+' / '+k,ok)

def main():
    guard()
    for stage in ['core','router','revision','validity']:
        record=json.loads((OUT/'run_reports'/f'{stage}.json').read_text())
        check('completed stage: '+stage,record['stage']==stage and record['membership_indicators_checked']>0)
        check('same declared input manifest: '+stage,record.get('input_manifest_sha256')==digest(OUT/'INPUT_MANIFEST.json'))
    p2=pd.read_csv(OUT/'confirm/P2_conformal.csv')
    check('P2 full grid',len(p2)==224 and not p2.duplicated(['model','variety','alpha']).any())
    sens=pd.read_csv(OUT/'sens/S91_calibration_sensitivity.csv')
    s1=pd.read_csv(OUT/'confirm/S1_calib_efficiency.csv')
    s1draws=pd.read_csv(OUT/'confirm/S1_draws.csv.gz')
    provenance=json.loads((OUT/'CORE_RESAMPLING.json').read_text())
    own=pd.read_csv(OUT/'final_audit/own_coverage_diagnostic.csv')
    multi=pd.read_csv(OUT/'revision/multiplicity.csv')
    check('joint Holm family',len(multi)==40 and close(adjusted(multi.p_exact),multi.p_holm_40))
    check('conditional Holm family',len(own)==28 and close(adjusted(own.p_deficit),own.p_holm_28))
    checked_points=checked_intervals=checked_s1_draws=checked_budget_points=0
    for m in MODELS:
        guard();print('Checking corrected memberships and intervals:',m,flush=True)
        arrays=independently_read(m);cs,ca,ck=arrays['calibration'];ts,ta,tk=arrays['test'];n=len(ts)
        state=next(x for x in provenance['models'] if x['model']==m)
        rng=np.random.default_rng();rng.bit_generator.state=state['fixed_rng_state_before']
        bs=rng.integers(0,n,(2000,n))
        check('fixed draw hash '+m,hashlib.sha256(bs.tobytes()).hexdigest()==state['fixed_indices_sha256'])
        weights=np.stack([np.bincount(x,minlength=n) for x in bs]).astype(np.int16)
        for alpha in ALPHAS:
            qm=quantile(ck[:,0],alpha);qq=np.array([quantile(ck[:,j],alpha) for j in range(7)])
            cv,sz=membership(ts,ta,qm);oc,oz=membership(ts,ta,qq)
            check('key membership invariant '+m+str(alpha),np.array_equal(cv,tk<=qm) and np.array_equal(oc,tk<=qq))
            gap=cv.astype(int)-cv[:,0,None]
            bgap=weights@gap/n;bo=weights@oz/n;bratio=bo/bo[:,0,None]
            for j,v in enumerate(VERSIONS):
                r=p2[(p2.model==m)&(p2.variety==v)&np.isclose(p2.alpha,alpha)].iloc[0]
                expected=[cv[:,j].mean(),gap[:,j].mean(),sz[:,j].mean(),oc[:,j].mean(),oz[:,j].mean(),oz[:,j].mean()/oz[:,0].mean(),qm,qq[j]]
                actual=r[['cov_msathr','d_cov','size_msathr','cov_ownthr','size_ownthr','size_ratio','q_msa','q_own']]
                check('P2 point '+m+v+str(alpha),close(actual,expected));checked_points+=len(expected)
                expected=np.r_[np.percentile(bgap[:,j],[2.5,97.5]),np.percentile(bratio[:,j],[2.5,97.5])]
                check('P2 fixed intervals '+m+v+str(alpha),close(r[['d_cov_lo','d_cov_hi','size_ratio_lo','size_ratio_hi']],expected));checked_intervals+=4
        # Replay every S1 selection in its original RNG order. Verify stored
        # quantiles, index hashes, and membership counts using sorted-score CDFs.
        for j,v in enumerate(VERSIONS):
            kt=np.sort(tk[:,j]);all_scores=np.sort(ts[:,j].ravel())
            for k in [25,50,100,150,200,250,400]:
                guard();dd=s1draws[(s1draws.model==m)&(s1draws.variety==v)&(s1draws.n_cal==k)].sort_values('draw')
                check('S1 draw grid '+m+v+str(k),len(dd)==500 and dd.draw.tolist()==list(range(500)))
                for r in dd.itertuples():
                    ix=rng.choice(len(cs),k,replace=False);q=quantile(ck[ix,j],.3)
                    # CSV round trips are checked against the exact recomputed
                    # threshold; membership is evaluated at that exact value.
                    check('S1 replay '+m+v+str(k)+'/'+str(r.draw),close(q,r.quantile) and
                        hashlib.sha256(ix.tobytes()).hexdigest()==r.calibration_indices_sha256 and
                        np.searchsorted(kt,q,side='right')==r.covered and
                        np.searchsorted(all_scores,q,side='right')==r.set_members)
                    checked_s1_draws+=1
                vals=dd.covered.to_numpy()/n;r=s1[(s1.model==m)&(s1.variety==v)&(s1.n_cal==k)].iloc[0]
                exp=[vals.mean(),vals.std(),*np.percentile(vals,[2.5,97.5]),
                    ((20*dd.covered>=13*n)&(20*dd.covered<=15*n)).mean(),(20*dd.covered>=13*n).mean(),dd.set_members.mean()/n]
                check('S1 summary '+m+v+str(k),close(r[['cov','sd','lo','hi','p_within5','p_ge_minus5','set_size']],exp))
        rr=np.random.default_rng(1);gaps=[];ratios=[]
        for b in range(1000):
            if b%100==0:guard()
            ix=rr.integers(0,len(cs),len(cs));it=rr.integers(0,n,n)
            qq=np.array([quantile(ck[ix,j],.3) for j in range(7)])
            cv,_=membership(ts[it],ta[it],qq[0]);_,size=membership(ts[it],ta[it],qq)
            gaps.append(cv.mean(0)-cv[:,0].mean());ratios.append(size.mean(0)/size[:,0].mean())
        for j,v in enumerate(VERSIONS):
            if not j:continue
            r=sens[(sens.model==m)&(sens.variety==v)].iloc[0]
            exp=np.r_[np.percentile(np.asarray(gaps)[:,j],[2.5,97.5]),np.percentile(np.asarray(ratios)[:,j],[2.5,97.5])]
            check('P2 double intervals '+m+v,close(r[['p2_dcov_lo_rs','p2_dcov_hi_rs','p2_szr_lo_rs','p2_szr_hi_rs']],exp));checked_intervals+=4
        qm=quantile(ck[:,0],.3);cv,_=membership(ts,ta,qm)
        for j,v in enumerate(VERSIONS):
            qq=quantile(ck[:,j],.3);covered,_=membership(ts,ta,qq);k=int(covered[:,j].sum())
            r=own[(own.model==m)&(own.variety==v)].iloc[0]
            b=binomtest(k,n,.7,alternative='less');ci=binomtest(k,n).proportion_ci(.95,method='exact')
            check('conditional coverage '+m+v,close([r.covered,r.coverage,r.p_deficit,r.ci_low,r.ci_high],[k,k/n,b.pvalue,ci.low,ci.high]))
            if v not in ['MSA','ENG']:
                pos=int((cv[:,j]&~cv[:,0]).sum());neg=int((~cv[:,j]&cv[:,0]).sum())
                p=binomtest(pos,pos+neg,.5).pvalue if pos+neg else 1.
                r=multi[(multi.model==m)&(multi.variety==v)&(multi.metric=='conformal_coverage')].iloc[0]
                check('paired coverage test '+m+v,close([r.discordant_positive,r.discordant_negative,r.p_exact],[pos,neg,p]))
        # Check saved draw-level budget rows at every distinct threshold, and
        # independently reconstruct all thresholds in draws 0 and 999.
        perm=np.load(ROOT/'results/revision/resampling_indices.npz')['calibration_permutations']
        chunks=[]
        for ch in pd.read_csv(OUT/'revision/equal_budget_draws.csv.gz',chunksize=100000,float_precision='round_trip'):
            ch=ch[ch.model==m]
            if len(ch):chunks.append(ch)
        draws=pd.concat(chunks,ignore_index=True)
        check('budget draw grid '+m,len(draws)==3*7*1000*4*7 and not draws.duplicated(['budget','alpha','draw','method','variety']).any())
        for v,dd in draws.groupby('variety'):
            j=VERSIONS.index(v);kk=np.sort(tk[:,j]);ss=np.sort(ts[:,j].ravel())
            expected_cov=np.searchsorted(kk,dd['quantile'],side='right')/n
            expected_size=np.searchsorted(ss,dd['quantile'],side='right')/n
            check('all budget memberships '+m+v,close(dd.coverage,expected_cov) and close(dd.set_size,expected_size));checked_budget_points+=2*len(dd)
        for (B,alpha,draw,method),dd in draws[draws.draw.isin([0,999])].groupby(['budget','alpha','draw','method']):
            ix=perm[draw,:B//7]
            if method=='Oracle':q=[quantile(ck[ix,j],alpha) for j in range(7)]
            elif method=='Pooled':q=[quantile(ck[ix].ravel(),alpha)]*7
            else:q=[quantile(ck[perm[draw,:B] if method=='MSA_row_budget' else ix,0],alpha)]*7
            dd=dd.set_index('variety').loc[VERSIONS]
            check('budget threshold spot replay '+m+str((B,alpha,draw,method)),close(dd['quantile'],q))
        grouped=draws.groupby(['budget','alpha','draw','method'],sort=False)
        macro=draws[draws.variety.isin(VERSIONS[1:6])].groupby(['budget','alpha','draw','method'],as_index=False)[['coverage','set_size']].mean()
        macro['variety']='DIALECT_MACRO';combined=pd.concat([draws,macro],ignore_index=True)
        summary=pd.read_csv(OUT/'revision/equal_budget.csv')
        for key,dd in combined.groupby(['budget','alpha','method','variety']):
            B,alpha,method,v=key
            r=summary[(summary.model==m)&(summary.budget==B)&np.isclose(summary.alpha,alpha)&(summary.method==method)&(summary.variety==v)].iloc[0]
            exp=[dd.coverage.mean(),*np.percentile(dd.coverage,[2.5,97.5]),dd.set_size.mean(),*np.percentile(dd.set_size,[2.5,97.5])]
            check('budget summary '+m+str(key),close(r[['coverage','coverage_draw_lo','coverage_draw_hi','set_size','size_draw_lo','size_draw_hi']],exp))
    invariant_columns('sens/S91_calibration_sensitivity.csv',[c for c in sens if c.startswith('p2_')]+['verdict','qm_msa_median_corrected'])
    invariant_columns('validity/L1_ifm_filter.csv',['dcov','dcov_lo','dcov_hi','kept_dcov','kept_dcov_lo','kept_dcov_hi'])
    invariant_columns('validity/L2_fidelity.csv',['dcov','dcov_lo','dcov_hi'])
    invariant_columns('validity/L4_aradice.csv',['dcov','dcov_lo','dcov_hi','size_ratio'])
    invariant_columns('audit_recomputed/sensitivity_recomputed.csv',['dcov','dcov_lo','dcov_hi'])
    for name in ['version_operating_points','english_contrasts','multiplicity']:
        old=pd.read_csv(ROOT/f'results/revision/{name}.csv');new=pd.read_csv(OUT/f'revision/{name}.csv')
        a=old[old.metric!='conformal_coverage'];b=new[new.metric!='conformal_coverage']
        fields=[c for c in old if c!='p_holm_40']
        for c in fields:
            check('nonconformal revision unchanged '+name+'/'+c,close(a[c],b[c]) if pd.api.types.is_numeric_dtype(a[c]) else a[c].equals(b[c]))
    baseline=ROOT.parent/'audit/R2B_BASELINE_HASHES.json'
    if baseline.exists():
        hashes=json.loads(baseline.read_text());protected=[p for p in hashes if p.startswith(('reproducibility/results/','reproducibility/scripts/','reproducibility/data/','reproducibility/plan/','reproducibility/logs/'))]
        for p in protected:check('preserved historical input '+p,digest(ROOT.parent/p)==hashes[p])
    changed=pd.read_csv(OUT/'P2_before_after.csv')
    principal=p2[np.isclose(p2.alpha,.3)&p2.variety.isin(VERSIONS[1:6])]
    summary={'P2_scalar_points_checked':checked_points,'P2_interval_endpoints_checked':checked_intervals,
        'S1_calibration_draws_replayed':checked_s1_draws,'budget_membership_values_checked':checked_budget_points,
        'budget_quantile_replay_scope':'draws 0 and 999 at all budgets, alpha values, methods and versions; all draw membership values and summaries checked',
        'P2_primary_negative_gaps':int((principal.d_cov<0).sum()),
        'P2_primary_fixed_intervals_below_zero':int((principal.d_cov_hi<0).sum()),
        'P2_primary_double_intervals_below_zero':int((sens[sens.variety.isin(VERSIONS[1:6])].p2_dcov_hi_rs<0).sum()),
        'P2_max_abs_coverage_change':float(changed.cov_msathr_change.abs().max()),
        'interpretation_limit':'Stored-score computational consistency; no semantic-equivalence validation, new inference, or full-precision recovery.'}
    (OUT/'VERIFICATION_CHECKS.json').write_text(json.dumps({'all_passed':True,'checks':CHECKS,'summary':summary},indent=2)+'\n')
    outputs={str(p.relative_to(OUT)):digest(p) for p in OUT.rglob('*') if p.is_file() and p.suffix not in ['.log','.lock'] and p.name not in ['RUN_STATUS.json','VERIFIED_OUTPUTS.json']}
    (OUT/'VERIFIED_OUTPUTS.json').write_text(json.dumps({'all_passed':True,'files':outputs},indent=2)+'\n')
    stage_report('verify',summary)

if __name__=='__main__':main()
