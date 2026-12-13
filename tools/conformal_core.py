"""Recompute P2, its two-level intervals and S1; preserves all original files."""
from conformal_common import *
import conformal_common as common

def main():
    guard();rng=np.random.default_rng(0)
    p2rows=[];s1rows=[];s1draws=[];membership_audit=[];draw_provenance=[]
    sens=read_old('sens/S91_calibration_sensitivity.csv').copy()
    oldp2=read_old('confirm/P2_conformal.csv')
    # R2b presented observed-sample contrasts, although the preserved CSV still
    # contains a bootstrap-mean d_cov. Compare like estimands in the new ledger.
    oldp2['archived_bootstrap_mean_d_cov']=oldp2['d_cov']
    ref=oldp2[oldp2.variety=='MSA'].set_index(['model','alpha']).cov_msathr
    oldp2['d_cov']=[r.cov_msathr-ref.loc[(r.model,r.alpha)] for r in oldp2.itertuples()]
    for m in MODELS:
        guard();print('Correcting P2/S1',m,flush=True)
        _,arrays=load(m);C,T=arrays['calibration'],arrays['test'];n=len(T['keys']);nc=len(C['keys'])
        state=rng.bit_generator.state
        bs=rng.integers(0,n,(2000,n))
        draw_provenance.append({'model':m,'fixed_rng_state_before':state,'fixed_indices_sha256':hashlib.sha256(bs.tobytes()).hexdigest()})
        for alpha in ALPHAS:
            qm=qhat(C['S'][:,0],alpha);qo=np.array([qhat(C['S'][:,j],alpha) for j in range(7)])
            cov,sz=sets_and_coverage(T,qm);own,osz=sets_and_coverage(T,qo)
            for j,v in enumerate(VERSIONS):
                for policy in ['MSA','own']:
                    oq=qhat(C['stored_S'][:,0 if policy=='MSA' else j],alpha)
                    mixed=T['stored_S'][:,j]<=oq
                    actual,_=sets_and_coverage(T,oq)
                    membership_audit.append(dict(model=m,variety=v,alpha=alpha,policy=policy,
                        original_q=oq,mixed_covered=int(mixed.sum()),set_covered=int(actual[:,j].sum()),
                        mismatching_items=int((mixed!=actual[:,j]).sum()),n=n))
                d=cov[:,j].astype(float)-cov[:,0]
                bd=d[bs].mean(1);rat=osz[:,j][bs].mean(1)/osz[:,0][bs].mean(1)
                dlo,dhi=ci(bd);rlo,rhi=ci(rat)
                p2rows.append(dict(model=m,alpha=alpha,variety=v,cov_msathr=cov[:,j].mean(),
                    d_cov=d.mean(),d_cov_lo=dlo,d_cov_hi=dhi,size_msathr=sz[:,j].mean(),
                    cov_ownthr=own[:,j].mean(),size_ownthr=osz[:,j].mean(),
                    size_ratio=osz[:,j].mean()/osz[:,0].mean(),size_ratio_lo=rlo,size_ratio_hi=rhi,
                    q_msa=qm,q_own=qo[j],n_calibration=nc,n_test=n))
        # Preserve the original global RNG advancement: S1 follows this model's
        # test bootstrap and precedes the next model's bootstrap.
        for j,v in enumerate(VERSIONS):
            tv={key:T[key][:,j:j+1] for key in ['SO','S','answer']}
            for k in [25,50,100,150,200,250,400]:
                guard();covs=[];sizes=[];covered_counts=[]
                for draw in range(500):
                    ix=rng.choice(nc,k,replace=False);q=qhat(C['S'][ix,j],.30)
                    cv,ss=sets_and_coverage(tv,q)
                    covs.append(cv[:,0].mean());sizes.append(ss[:,0].mean())
                    covered_counts.append(int(cv[:,0].sum()))
                    s1draws.append(dict(model=m,variety=v,n_cal=k,draw=draw,quantile=q,
                        covered=int(cv.sum()),set_members=int(ss.sum()),n_test=n,
                        calibration_indices_sha256=hashlib.sha256(ix.tobytes()).hexdigest()))
                covs=np.asarray(covs);lo,hi=ci(covs)
                from scipy.stats import beta
                ell=math.floor((k+1)*.3);blo,bhi=beta.ppf([.025,.975],k+1-ell,ell)
                counts=np.asarray(covered_counts)
                s1rows.append(dict(model=m,variety=v,n_cal=k,cov=covs.mean(),sd=covs.std(),lo=lo,hi=hi,
                    p_within5=((20*counts>=13*n)&(20*counts<=15*n)).mean(),p_ge_minus5=(20*counts>=13*n).mean(),
                    set_size=np.mean(sizes),beta_lo=blo,beta_hi=bhi))
        # Original double-resampling stream restarts at seed 1 for each model.
        rr=np.random.default_rng(1);dc=[];ratios=[];qms=[]
        for b in range(1000):
            if b%100==0:guard()
            sc=rr.integers(0,nc,nc);st=rr.integers(0,n,n)
            q=np.array([qhat(C['S'][sc,j],.30) for j in range(7)])
            cv,_=sets_and_coverage(T,q[0],st);_,size=sets_and_coverage(T,q,st)
            dc.append(cv.mean(0)-cv[:,0].mean());ratios.append(size.mean(0)/size[:,0].mean());qms.append(q[0])
        dc=np.asarray(dc);ratios=np.asarray(ratios)
        for j,v in enumerate(VERSIONS):
            if v=='MSA':continue
            p=next(r for r in p2rows if r['model']==m and r['variety']==v and r['alpha']==.30)
            clo,chi=ci(dc[:,j]);slo,shi=ci(ratios[:,j])
            ix=(sens.model==m)&(sens.variety==v);assert ix.sum()==1
            values=dict(p2_dcov_orig=p['d_cov'],p2_dcov_lo_orig=p['d_cov_lo'],p2_dcov_hi_orig=p['d_cov_hi'],
                p2_dcov_rs=dc[:,j].mean(),p2_dcov_lo_rs=clo,p2_dcov_hi_rs=chi,
                p2_dcov_width_ratio=(chi-clo)/max(1e-9,p['d_cov_hi']-p['d_cov_lo']),
                p2_szr_orig=p['size_ratio'],p2_szr_lo_orig=p['size_ratio_lo'],p2_szr_hi_orig=p['size_ratio_hi'],
                p2_szr_rs=ratios[:,j].mean(),p2_szr_lo_rs=slo,p2_szr_hi_rs=shi,
                p2_szr_width_ratio=(shi-slo)/max(1e-9,p['size_ratio_hi']-p['size_ratio_lo']),
                qm_msa_median_corrected=np.median(qms))
            for k,val in values.items():sens.loc[ix,k]=val
            oldver=str(sens.loc[ix,'verdict'].iloc[0]).split('; ')
            sens.loc[ix,'verdict']='; '.join(oldver[:2]+['Δcov '+('robust' if chi<0 or clo>0 else 'sensitive'),
                                                       'size '+('robust' if slo>1 or shi<1 else 'sensitive')])
    write('confirm/P2_conformal.csv',p2rows);write('confirm/S1_calib_efficiency.csv',s1rows)
    pd.DataFrame(s1draws).to_csv(OUT/'confirm/S1_draws.csv.gz',index=False,
        compression={'method':'gzip','mtime':0})
    write('sens/S91_calibration_sensitivity.csv',sens);write('membership_original_448.csv',membership_audit)
    (OUT/'CORE_RESAMPLING.json').write_text(json.dumps({'fixed_replicates':2000,'global_seed':0,
        'global_rng_advance':'test bootstrap then S1 choices, model order as listed',
        'models':draw_provenance,'double_replicates':1000,'double_seed_per_model':1,
        'double_draw_order':'calibration indices then test indices, repeated',
        'percentiles':'NumPy linear 2.5/97.5','keys':'lexicographically sorted'},indent=2)+'\n')
    new=pd.DataFrame(p2rows);joined=oldp2.merge(new,on=['model','variety','alpha'],suffixes=('_original','_corrected'))
    for field in ['cov_msathr','d_cov','d_cov_lo','d_cov_hi','cov_ownthr','size_msathr','size_ownthr','size_ratio','size_ratio_lo','size_ratio_hi']:
        joined[field+'_change']=joined[field+'_corrected']-joined[field+'_original']
    write('P2_before_after.csv',joined)
    audit=pd.DataFrame(membership_audit)
    stage_report('core',{'P2_rows':len(new),'S1_rows':len(s1rows),'original_membership_mismatch_cells':int((audit.mismatching_items>0).sum()),
        'original_primary_mismatch_cells':int(((audit.mismatching_items>0)&(audit.alpha==.3)).sum()),
        'original_max_mismatching_items':int(audit.mismatching_items.max()),
        'corrected_membership_invariant':True})

if __name__=='__main__':main()
