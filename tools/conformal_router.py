"""Replay the unchanged auxiliary text router, then correct S2 set accounting.

The private text snapshot is never copied to the publication archive. Released
assignments contain only existing keys, variety labels and router probabilities.
"""
from conformal_common import *
import argparse,zlib

def features(strings):
    x=np.zeros((len(strings),8192),np.float32)
    for i,s in enumerate(strings):
        s=' '+str(s)+' '
        for k in (2,3):
            for j in range(len(s)-k+1):x[i,zlib.crc32(s[j:j+k].encode())%8192]+=1
        norm=np.linalg.norm(x[i]);x[i]/=norm if norm>0 else 1
    return x

def replay(text_path):
    guard();df=pd.read_csv(text_path)
    assert not df.duplicated(['key','dialect']).any()
    text=df.question.astype(str)+' '+df.choices.astype(str).str.replace('|||',' ',regex=False)
    lookup=dict(zip(zip(df.key,df.dialect),text));keys=sorted(SPLITS['router_train'])
    xr=features([lookup[k,v] for k in keys for v in VERSIONS]);y=np.tile(np.arange(7),len(keys))
    w=np.zeros((8192,7),np.float32);b=np.zeros(7,np.float32);Y=np.eye(7,dtype=np.float32)[y];n=len(y)
    for iteration in range(300):
        if iteration%25==0:guard();print('Original router iteration',iteration,flush=True)
        z=xr@w+b;z-=z.max(1,keepdims=True);p=np.exp(z);p/=p.sum(1,keepdims=True);g=(p-Y)/n
        w-=.5*(xr.T@g+w/n);b-=.5*g.sum(0)
    result=[]
    for part in ['calibration','test']:
        keys=sorted(SPLITS[part]);x=features([lookup[k,v] for k in keys for v in VERSIONS])
        z=x@w+b;z-=z.max(1,keepdims=True);p=np.exp(z);p/=p.sum(1,keepdims=True)
        for (k,v),pr in zip([(k,v) for k in keys for v in VERSIONS],p):
            result.append(dict(split=part,key=k,variety=v,**{f'prob_{d}':float(pr[j]) for j,d in enumerate(VERSIONS)}))
    write('router_assignments.csv',result)
    (OUT/'ROUTER_PROVENANCE.json').write_text(json.dumps({'input_sha256':sha(text_path),
        'input_text_redistributed':False,'router_training_keys':404,'router_training_rows':2828,
        'configuration':'Original CRC32 character 2/3-grams, 8192 bins, L2=1, 300 zero-initialised gradient steps, learning rate .5',
        'purpose':'Replay existing auxiliary classifier; no new experiment, tuning or LLM inference',
        'assignments_sha256':sha(OUT/'router_assignments.csv')},indent=2)+'\n')

def policies(c,pc,pt,alpha):
    qm=qhat(c[:,0],alpha);qp=qhat(c.ravel(),alpha);qo=np.array([qhat(c[:,j],alpha) for j in range(7)])
    predc=pc.argmax(-1);predt=pt.argmax(-1)
    qg=np.array([qhat(c[predc==g],alpha) if (predc==g).sum()>=20 else qp for g in range(7)])
    order=np.argsort(-pt,axis=-1);ordered=np.take_along_axis(pt,order,axis=-1)
    # Include the first component crossing 0.90, exactly as the original code.
    counts=(np.cumsum(ordered,axis=-1)<.90).sum(-1)+1
    mask=np.arange(7)<counts[...,None]
    qpl=np.where(mask,qg[order],-np.inf).max(-1)
    return {'msa_only':np.full(predt.shape,qm),'pooled':np.full(predt.shape,qp),
            'oracle':np.broadcast_to(qo,predt.shape),'text_router':qg[predt],'plausible_set':qpl}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--text-input',type=Path);a=ap.parse_args();guard()
    if not (OUT/'router_assignments.csv').exists():
        if a.text_input is None:raise SystemExit('Supply existing private snapshot with --text-input, or released router_assignments.csv.')
        replay(a.text_input)
    rows=pd.read_csv(OUT/'router_assignments.csv',float_precision='round_trip').set_index(['split','key','variety']);probs={}
    for part in ['calibration','test']:
        ix=pd.MultiIndex.from_product([[part],sorted(SPLITS[part]),VERSIONS])
        probs[part]=rows.loc[ix,[f'prob_{v}' for v in VERSIONS]].to_numpy(np.float32).reshape(-1,7,7)
    old=read_old('confirm/S2_variety_aware.csv');result=[];checks=[]
    for m in MODELS:
        guard();_,arr=load(m);c,t=arr['calibration'],arr['test']
        accuracy=(probs['test'].argmax(-1)==np.arange(7)[None,:]).mean()
        for alpha in [.20,.30]:
            for mode,scores in [('historical',c['stored_S']),('corrected',c['S'])]:
                for method,q in policies(scores,probs['calibration'],probs['test'],alpha).items():
                    cv,sz=sets_and_coverage(t,q)
                    if mode=='historical':cv=t['stored_S']<=q
                    for j,v in enumerate(VERSIONS):
                        if mode=='historical':
                            r=old[(old.model==m)&(old.alpha==alpha)&(old.method==method)&(old.variety==v)].iloc[0]
                            differences=[abs(cv[:,j].mean()-r.coverage),abs(sz[:,j].mean()-r.set_size),abs(accuracy-r.router_acc)]
                            checks.append(dict(model=m,alpha=alpha,method=method,variety=v,max_difference=max(differences)))
                        else:result.append(dict(model=m,alpha=alpha,method=method,variety=v,
                            coverage=cv[:,j].mean(),set_size=sz[:,j].mean(),router_acc=accuracy))
    write('router_historical_replay_checks.csv',checks)
    assert max(x['max_difference'] for x in checks)<1e-12,'Router replay differs; inspect before publishing corrected S2.'
    write('confirm/S2_variety_aware.csv',result)
    stage_report('router',{'rows':len(result),'historical_replay_checks':len(checks),'max_historical_difference':max(x['max_difference'] for x in checks)})

if __name__=='__main__':main()
