"""Recompute only conformal fields in the existing validity/screen analyses."""
from conformal_common import *
from audit_screen import read,flags

def replace_contrast(table,mask,d,draws,prefix=''):
    assert mask.sum()==1
    lo,hi=ci(d[draws].mean(1))
    table.loc[mask,[prefix+'dcov',prefix+'dcov_lo',prefix+'dcov_hi']]=[d.mean(),lo,hi]

def main():
    guard();rng=np.random.default_rng(0)
    l1=read_old('validity/L1_ifm_filter.csv').copy();l2=read_old('validity/L2_fidelity.csv').copy()
    l4=read_old('validity/L4_aradice.csv').copy()
    excluded=json.loads((ROOT/'data/ifm_excluded.json').read_text())['excluded']
    ex={d:{k for dd,k in excluded if dd==d} for d in ['UAE','EGY','KSA','SYR','MAG']}
    main_arrays={m:load(m)[1] for m in MODELS}
    # Match the legacy all-mode RNG order for the affected coverage intervals:
    # L1 full/filtered, L2 low/mid/high/all, then L4, without rerunning unrelated
    # P1, accuracy or answer-change estimates.
    for m in MODELS:
        guard();a=main_arrays[m];c,t=a['calibration'],a['test']
        cv,_=sets_and_coverage(t,qhat(c['S'][:,0],.3))
        for v in ['UAE','EGY','KSA','SYR','MAG']:
            j=VERSIONS.index(v);d=cv[:,j].astype(float)-cv[:,0]
            mask=(l1.model==m)&(l1.dialect==v)
            draws=rng.integers(0,len(d),(400,len(d)));replace_contrast(l1,mask,d,draws)
            keep=np.array([k not in ex[v] for k in t['keys']]);dk=d[keep]
            draws=rng.integers(0,len(dk),(400,len(dk)));replace_contrast(l1,mask,dk,draws,'kept_')
    fid=pd.read_csv(ROOT/'results/fidelity.csv')
    for m in MODELS:
        guard();a=main_arrays[m];c,t=a['calibration'],a['test']
        cv,_=sets_and_coverage(t,qhat(c['S'][:,0],.3))
        for v in ['UAE','EGY','KSA','SYR','MAG']:
            j=VERSIONS.index(v);d=cv[:,j].astype(float)-cv[:,0]
            scores=fid[fid.dialect==v].set_index('key').loc[t['keys']].sim_all.to_numpy()
            terc=pd.qcut(pd.Series(scores).rank(method='first'),3,labels=['low','mid','high']).to_numpy()
            for name in ['low','mid','high','all']:
                keep=np.ones(len(d),bool) if name=='all' else terc==name;dd=d[keep]
                draws=rng.integers(0,len(dd),(400,len(dd)))
                mask=(l2.model==m)&(l2.dialect==v)&(l2.tercile==name)
                replace_contrast(l2,mask,dd,draws)
    ara=json.loads((ROOT/'data/aradice_splits.json').read_text());av=['MSA','EGY','LEV']
    for m in MODELS:
        guard();print('Correcting AraDiCE coverage',m,flush=True)
        df=pd.read_csv(ROOT/f'results/aradice_scores_{m}.csv',dtype={'key':str})
        assert not df.duplicated(['key','dialect']).any()
        c=matrix(df,ara['calibration'],av);t=matrix(df,ara['test'],av)
        qm=qhat(c['S'][:,0],.3);cov,_=sets_and_coverage(t,qm)
        qs=np.array([qhat(c['S'][:,j],.3) for j in range(3)]);_,sizes=sets_and_coverage(t,qs)
        for j,v in enumerate(av[1:],1):
            d=cov[:,j].astype(float)-cov[:,0];draws=rng.integers(0,len(d),(2000,len(d)))
            mask=(l4.model==m)&(l4.variety==v);replace_contrast(l4,mask,d,draws)
            l4.loc[mask,'size_ratio']=sizes[:,j].mean()/sizes[:,0].mean()
    for name,table in [('L1_ifm_filter',l1),('L2_fidelity',l2),('L4_aradice',l4)]:
        write(f'validity/{name}.csv',table)
    # The published 80-key sensitivity uses seed 0 anew in every scenario.
    ratings=read(ROOT/'results/audit_recomputed/ratings_session1_400.csv')
    keys=sorted({r['key'] for r in ratings});by={(r['key'],r['dialect']):flags(r) for r in ratings}
    screen=read_old('audit_recomputed/sensitivity_recomputed.csv').copy()
    for m,short in zip(MODELS,['ALLaM','Fanar','Qwen3','Gemma']):
        guard();frames=[pd.read_csv(ROOT/f'results/{prefix}{m}.csv',dtype={'key':str})
                        for prefix in ['scores_','confirm_scores_']]
        df=pd.concat(frames,ignore_index=True);assert not df.duplicated(['key','dialect']).any()
        t=matrix(df,keys);c=main_arrays[m]['calibration'];cov,_=sets_and_coverage(t,qhat(c['S'][:,0],.3))
        for v in ['UAE','EGY','KSA','SYR','MAG']:
            j=VERSIONS.index(v)
            for scenario in ['original','excl_basic','cf_basic','cf_strict']:
                keep=np.ones(len(keys),bool);x=cov[:,j].copy()
                if scenario=='excl_basic':keep=np.array([not by[k,v]['basic'] for k in keys])
                elif scenario.startswith('cf_'):
                    mask=np.array([by[k,v][scenario[3:]] for k in keys]);x[mask]=cov[mask,0]
                d=x[keep].astype(float)-cov[keep,0]
                draws=np.random.default_rng(0).integers(0,len(d),(2000,len(d)))
                mask=(screen.model==short)&(screen.d==v)&(screen.scen==scenario)
                replace_contrast(screen,mask,d,draws)
    write('audit_recomputed/sensitivity_recomputed.csv',screen)
    stage_report('validity',{'L1_rows':len(l1),'L2_rows':len(l2),'L4_rows':len(l4),'screen_sensitivity_rows':len(screen),
        'fields_changed':'dcov and its percentile limits; kept_dcov fields for L1; size_ratio for AraDiCE',
        'seed':0,'legacy_rng_sequence':'L1 then L2 then L4, original loop/key order; screen resets by scenario',
        'replicates':{'L1':400,'L2':400,'L4':2000,'screen':2000},
        'unchanged':'all non-conformal measures, screening ratings and screening-rate intervals'})

if __name__=='__main__':main()
