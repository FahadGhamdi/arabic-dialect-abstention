"""Correct affected revision analyses, using the archived resampling indices."""
from conformal_common import *
from scipy.stats import binomtest
import gzip

def main():
    guard();saved=np.load(ROOT/'results/revision/resampling_indices.npz')
    bs=saved['test_bootstrap'];perms=saved['calibration_permutations']
    absolute=read_old('revision/version_operating_points.csv').copy()
    english=read_old('revision/english_contrasts.csv').copy()
    multi=read_old('revision/multiplicity.csv').copy();diagnostics=[];budgets=[]
    drawfile=OUT/'revision/equal_budget_draws.csv.gz';drawfile.parent.mkdir(parents=True,exist_ok=True)
    with drawfile.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0) as gz:
        import io
        text=io.TextIOWrapper(gz,encoding='utf-8',newline='');writer=csv.writer(text)
        writer.writerow(['model','budget','alpha','draw','method','variety','coverage','set_size','quantile'])
        for m in MODELS:
            guard();print('Correcting revision analyses',m,flush=True)
            _,arr=load(m);c,t=arr['calibration'],arr['test'];n=len(t['keys'])
            q=qhat(c['S'][:,0],.30);cover,_=sets_and_coverage(t,q)
            boot=cover[bs].mean(1)
            for j,v in enumerate(VERSIONS):
                ix=(absolute.model==m)&(absolute.variety==v)&(absolute.metric=='conformal_coverage')
                assert ix.sum()==1
                lo,hi=ci(boot[:,j]);absolute.loc[ix,['value','lo','hi']]=[cover[:,j].mean(),lo,hi]
                if j:
                    ix=(english.model==m)&(english.variety==v)&(english.metric=='conformal_coverage')
                    assert ix.sum()==1;lo,hi=ci(boot[:,j]-boot[:,0])
                    english.loc[ix,['difference','lo','hi']]=[cover[:,j].mean()-cover[:,0].mean(),lo,hi]
                if v not in ['MSA','ENG']:
                    a,b=cover[:,j],cover[:,0];plus=int((a&~b).sum());minus=int((~a&b).sum())
                    p=binomtest(plus,plus+minus,.5).pvalue if plus+minus else 1.
                    ix=(multi.model==m)&(multi.variety==v)&(multi.metric=='conformal_coverage');assert ix.sum()==1
                    multi.loc[ix,['difference','discordant_positive','discordant_negative','p_exact']]=[a.mean()-b.mean(),plus,minus,p]
                qo=qhat(c['S'][:,j],.30);cv,_=sets_and_coverage(t,qo);k=int(cv[:,j].sum())
                result=binomtest(k,n,.7,alternative='less')
                interval=binomtest(k,n,.7).proportion_ci(.95,method='exact')
                diagnostics.append(dict(model=m,variety=v,calibration_n=len(c['keys']),rank=math.ceil((len(c['keys'])+1)*.7),
                    quantile=qo,calibration_boundary_ties=int((c['S'][:,j]==qo).sum()),test_n=n,covered=k,coverage=k/n,
                    nominal=.7,deficit=.7-k/n,ci_low=interval.low,ci_high=interval.high,p_deficit=result.pvalue))
            # The key scores below are indexed from the same option-score
            # matrix. CDF counts are checked against direct Boolean sets at
            # every distinct evaluated threshold, once per version.
            sc=[np.sort(t['S'][:,j]) for j in range(7)]
            so=[np.sort(t['SO'][:,j].ravel()) for j in range(7)];checked=set()
            for B in [175,350,700]:
                K=B//7
                for alpha in [.1,.15,.2,.25,.3,.35,.4]:
                    guard();records={method:[] for method in ['MSA_row_budget','MSA_matched_keys','Pooled','Oracle']}
                    for draw,perm in enumerate(perms):
                        if draw%100==0:guard()
                        ix=perm[:K]
                        qs={'MSA_row_budget':np.repeat(qhat(c['S'][perm[:B],0],alpha),7),
                            'MSA_matched_keys':np.repeat(qhat(c['S'][ix,0],alpha),7),
                            'Pooled':np.repeat(qhat(c['S'][ix].ravel(),alpha),7),
                            'Oracle':np.array([qhat(c['S'][ix,j],alpha) for j in range(7)])}
                        for method,qq in qs.items():
                            stats=np.array([[np.searchsorted(sc[j],qq[j],side='right')/n,
                                             np.searchsorted(so[j],qq[j],side='right')/n] for j in range(7)])
                            for j,v in enumerate(VERSIONS):
                                key=(j,float(qq[j]))
                                if key not in checked:
                                    a={k:t[k][:,j:j+1] for k in ['SO','S','answer']};cv,sz=sets_and_coverage(a,qq[j])
                                    assert stats[j,0]==cv.mean() and stats[j,1]==sz.mean()
                                    checked.add(key)
                                writer.writerow([m,B,alpha,draw,method,v,float(stats[j,0]),float(stats[j,1]),float(qq[j])])
                            records[method].append(stats)
                    for method,values in records.items():
                        values=np.asarray(values)
                        for j,v in list(enumerate(VERSIONS))+[(-1,'DIALECT_MACRO')]:
                            a=values[:,1:6].mean(1) if j==-1 else values[:,j]
                            lo,hi=ci(a)
                            budgets.append(dict(model=m,budget=B,alpha=alpha,method=method,variety=v,
                                rows=K if method=='MSA_matched_keys' else B,distinct_keys=B if method=='MSA_row_budget' else K,
                                coverage=a[:,0].mean(),coverage_draw_lo=lo[0],coverage_draw_hi=hi[0],
                                set_size=a[:,1].mean(),size_draw_lo=lo[1],size_draw_hi=hi[1]))
            print('Directly checked unique version/quantile memberships:',len(checked),flush=True)
        text.flush();text.detach()
    multi['p_holm_40']=holm(multi.p_exact)
    dg=pd.DataFrame(diagnostics);dg['p_holm_28']=holm(dg.p_deficit)
    write('revision/version_operating_points.csv',absolute);write('revision/english_contrasts.csv',english)
    write('revision/multiplicity.csv',multi);write('revision/equal_budget.csv',budgets)
    write('final_audit/own_coverage_diagnostic.csv',dg)
    stage_report('revision',{'resampling_indices_sha256':sha(ROOT/'results/revision/resampling_indices.npz'),
        'fixed_test_replicates':len(bs),'calibration_draws':len(perms),'budget_rows':len(budgets),
        'holm_family_size':len(multi),'holm_rejected':multi[multi.p_holm_40<.05].groupby('metric').size().to_dict(),
        'conditional_diagnostics':len(dg)})

if __name__=='__main__':main()
