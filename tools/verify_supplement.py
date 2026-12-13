"""Check the six supplementary tables directly against the archived CSVs.

Run from the versioned archive using Python 3.11+. Each table is keyed by
version, model, and where appropriate, discipline, measure or prompt.
"""
import csv
from pathlib import Path
import re

S = Path(__file__).resolve().parents[1] / 'manuscript'
F = S / 'supplementary/frozen/results'
MODELS = ['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b']
VERSIONS = ['MSA','MAG','SYR','EGY','KSA','UAE','ENG']
DIALECTS = VERSIONS[1:-1]
NAMES = ['ordersensitivity','rotationgaps','g1','g2','revision_domain_accuracy','revision_domain_answered_fraction']

def read(p):
    with p.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))

def get(rows,m,v,**filters):
    entry, = (r for r in rows if r['model']==m and r['variety']==v
              and all(r[k]==val for k,val in filters.items()))
    return entry

def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    a = read(F/'robust/R1_order_sensitivity.csv')
    b = read(F/'robust/R2_gap_stability.csv')
    c = read(F/'robust/R5_generation.csv')
    d = read(F/'supp/S102_gen_selective_risk.csv')
    e = read(S/'results/revision/discipline.csv')
    assert all(int(r['n'])==500 for r in a+c)
    sources = [(S/p).read_text() for p in ['main.tex','supplementary_tables.tex']]
    inputs = [re.findall(r'\\input\{generated/([^}]+)\.tex\}',s) for s in sources]
    assert inputs[1]==NAMES and len(inputs[0])==31
    assert len(set(inputs[0]+inputs[1]))==37
    assert set(inputs[0]+inputs[1])=={p.stem for p in (S/'generated').glob('*.tex')}
    for j,name in enumerate(NAMES,1):
        path = S/'generated'/(name+'.tex')
        rows = [line.split(' & ') for line in path.read_text().splitlines()
                if ' & ' in line and re.search(r'-?\d+\.\d{3}',line)]
        assert len(rows)==[7,10,28,7,20,20][j-1], name
        count=0
        for i,row in enumerate(rows):
            vals=[]
            def add(entry,*fields):
                vals.extend(float(entry[k]) for k in fields)
            if j==1:
                v=VERSIONS[i]
                assert row[0]==v
                for m in MODELS:
                    entry=get(a,m,v)
                    add(entry,'osr')
                    if v!='MSA':
                        add(entry,'d_osr','d_osr_lo','d_osr_hi')
            elif j==2:
                v=DIALECTS[i//2]
                item,prefix=[('Accuracy','d_acc'),('P1','d_p1')][i%2]
                assert row[0]==v+' / '+item
                for m in MODELS:
                    entry=get(b,m,v)
                    add(entry,prefix+'_avg',prefix+'_lo',prefix+'_hi')
                    rotations=[float(entry[prefix+'_k'+str(k)]) for k in range(4)]
                    assert max(rotations)<0 and float(entry[prefix+'_hi'])<0
                    assert abs(sum(rotations)/4-float(entry[prefix+'_avg']))<1e-10
            elif j==3:
                m,v=MODELS[i//7],VERSIONS[i%7]
                assert row[:2]==[['ALLaM','Fanar','Qwen3','Gemma-2-9B'][i//7],v]
                add(get(c,m,v,cond='G1'),'agreement','agr_lo','agr_hi','unextractable')
                add(get(d,m,v),'accepted','sel_risk_logit','sel_risk_gen')
            elif j==4:
                v=['MSA','EGY','KSA','MAG','SYR','UAE','ENG'][i]
                assert row[0]==v
                add(get(c,MODELS[0],v,cond='G2'),'agreement','gen_vs_chat_logit','unextractable','gen_acc')
            else:
                domain,n=[('Humanities',361),('STEM',315),('Social sciences',356),('Other',388)][i//5]
                v=DIALECTS[i%5]
                assert row[:3]==[domain if not i%5 else '',str(n),v]
                for m in MODELS:
                    entry=get(e,m,v,discipline=domain,metric=['accuracy','answered_fraction'][j-5])
                    assert int(entry['n'])==n
                    add(entry,'difference','lo','hi')
            expected=[format(0.0 if abs(x)<0.0005 else x,'.3f') for x in vals]
            actual=re.findall(r'-?\d+\.\d{3}', ' '.join(row))
            assert actual==expected,(name,i,actual,expected)
            count+=len(vals)
        assert count==[100,120,196,28,240,240][j-1]
        print(f'Table S{j}: {len(rows)} rows, {count} displayed estimates and interval entries checked.')
    for group in ['Humanities','STEM','Social sciences','Other']:
        for metric in ('accuracy','answered_fraction'):
            differences=[float(r['difference']) for r in e if r['discipline']==group and r['metric']==metric]
            assert len(differences)==20
            assert max(differences)<0 if group in ['Social sciences','Other'] else max(differences)>0
    assert sorted(DIALECTS,key=lambda v:float(get(c,MODELS[0],v,cond='G1')['logit_acc']))==sorted(
        DIALECTS,key=lambda v:float(get(c,MODELS[0],v,cond='G2')['gen_acc']))
    assert sum(float(x['diff'])==0 for x in d)==27
    assert round(float(get(d,MODELS[1],'ENG')['diff']),4)==-.0027
    assert max(abs(float(r['gen_acc'])-float(r['logit_acc'])) for r in c if r['cond']=='G1')<.014000001
    assert [sum(float(get(a,m,v)['d_osr_lo'])>0 for m in MODELS) for v in DIALECTS]==[4,4,4,3,1]
    rotations=[r for r in read(F/'sens/S91_rotation_sensitivity.csv') if r['variety'] in DIALECTS]
    assert len(rotations)==20 and all(float(r['hi_orig'])<0 for r in rotations)
    assert [(r['model'],r['variety']) for r in rotations if float(r['hi_rs'])>=0]==[(MODELS[0],'UAE')]
    print('All 924 decimal entries, 40 stratum sizes and the related narrative checks passed.')

if __name__=='__main__':
    main()
