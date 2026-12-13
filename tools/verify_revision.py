"""Read-only verification of the v2.0.3 deposit and the principal R3 claims."""
import csv, hashlib, json, re
from pathlib import Path

R = Path(__file__).resolve().parents[1]
S = R / 'manuscript'
C = R / 'results/round2c'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    with p.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def check_hashes(folder, entries):
    for rel, expected in entries.items():
        if sha(folder / rel) != expected:
            raise ValueError('SHA-256 mismatch for ' + rel)
    return len(entries)

def span(rows, field, factor=1, shift=0, decimals=2):
    values = [factor*(float(x[field])-shift) for x in rows]
    return [round(f(values), decimals) for f in (min, max)]

def main():
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    full = {p:h for h,p in (line.split('  ',1) for line in (R/'SHA256SUMS.txt').read_text().splitlines())}
    assert 'manuscript/main.tex' in full
    print('Files checked:',check_hashes(R, full))
    inp = json.loads((C/'INPUT_MANIFEST.json').read_text())
    out = json.loads((C/'VERIFIED_OUTPUTS.json').read_text())
    assert out['all_passed']
    assert check_hashes(R,inp)==32
    assert check_hashes(C,out['files'])==27
    assert check_hashes(S/'Definitions', json.loads((S/'docs/TEMPLATE_MANIFEST.json').read_text())['Definitions'])==10
    for f in (S/'results/round2c').rglob('*.csv'):
        assert sha(f)==sha(C/f.relative_to(S/'results/round2c')), f.name
    raw = read(C/'confirm/P2_conformal.csv')
    assert len(raw)==224
    dialects = {'MAG','SYR','EGY','KSA','UAE'}
    keys = lambda x: (x['model'].split('-')[0].lower(),x['variety'])
    select = lambda alpha:[a for a in raw if float(a['alpha'])==alpha and a['variety'] in dialects]
    p = {keys(a):a for a in select(.30)}
    s = {keys(a):a for a in read(C/'sens/S91_calibration_sensitivity.csv') if a['variety'] in dialects}
    assert len(p)==len(s)==20 and p.keys()==s.keys()
    assert all(float(a['d_cov_hi'])<0 and float(a['size_ratio_lo'])>1 for a in p.values())
    assert all(float(a['p2_dcov_hi_rs'])<0 and float(a['p2_szr_lo_rs'])>1 for a in s.values())
    assert span(s.values(),'p2_szr_width_ratio',decimals=1)==[2.7,4.3]
    assert span(s.values(),'s4_width_ratio')==[.95,1.42]
    group = lambda *vs: [r for r in p.values() if r['variety'] in vs]
    ms=group('MAG','SYR')
    assert len(ms)==8 and sum(float(a['cov_ownthr'])<.7 for a in ms)==6
    assert span(ms,'size_ratio',100,1,0)==[17,33]
    assert span(ms,'d_cov',-100,0,0)==[6,13]
    assert span(ms,'cov_ownthr',100,0,1)==[65.7,71.5]
    for v,bounds in [(('MAG',),[1.17,1.33]),(('SYR',),[1.18,1.23]),(('EGY',),[1.11,1.18]),(('KSA','UAE'),[1.08,1.17])]:
        assert span(group(*v),'size_ratio')==bounds
    assert sum(float(a['d_cov_lo'])<=0<=float(a['d_cov_hi']) for a in select(.1))==19
    assert round(100*max(abs(float(a['d_cov'])) for a in select(.1)),1)==1.8
    total=0
    for table in ('p2coverage','p2size'):
        seen=set()
        for line in (S/'generated'/(table+'.tex')).read_text().splitlines():
            row=line.split(' & ')
            if len(row)<3 or row[1] not in dialects:continue
            k=(row[0].split('-')[0].lower(),row[1])
            x,y=p[k],s[k]
            if table=='p2coverage':
                vals=[x['d_cov'],x['d_cov_lo'],x['d_cov_hi'],y['p2_dcov_lo_rs'],y['p2_dcov_hi_rs'],x['cov_ownthr'],x['size_ratio']]
            else:
                vals=[x['size_ownthr'],x['size_ratio'],x['size_ratio_lo'],x['size_ratio_hi'],y['p2_szr_lo_rs'],y['p2_szr_hi_rs']]
            got=re.findall(r'-?\d+\.\d+', ' '.join(row[2:]))
            assert got==[format(float(a),'.3f') for a in vals], (k,table,got,vals)
            seen.add(k)
            total+=len(got)
        assert seen==p.keys()
    assert total==260
    risk=[a for a in read(R/'results/confirm/S4_operational_selective.csv') if a['variety'] in dialects and float(a['target_risk'])==.20]
    assert len(risk)==20 and span(risk,'realised_risk',100,0,1)==[17.4,30.6]
    assert all(float(a['d_answered'])<0 for a in risk)
    assert sum(float(a['d_hi'])<0 for a in risk)==sum(float(a['s4_hi_rs'])<0 for a in s.values())==19
    mult=read(C/'revision/multiplicity.csv')
    assert len(mult)==40 and [sum(r['metric']==k and float(r['p_holm_40'])<.05 for r in mult) for k in ['conformal_coverage','answered_fraction']]==[20,19]
    cells=read(C/'membership_original_448.csv')
    missed=[a for a in cells if int(a['mismatching_items'])]
    assert len(cells)==448 and len(missed)==23 and sum(float(x['alpha'])==.30 for x in missed)==9
    assert max(int(x['mismatching_items']) for x in missed)==2
    delta=read(C/'P2_before_after.csv')
    assert round(100*max(abs(float(x['cov_msathr_change'])) for x in delta),3)==.141
    assert round(max(abs(float(x['size_ownthr_change'])) for x in delta),6)==.008451
    diag=read(C/'final_audit/own_coverage_diagnostic.csv')
    assert len(diag)==28 and [int(x['covered']) for x in diag if keys(x)==('allam','MAG')]==[933]
    doc=(S/'main.tex').read_text()
    assert len(re.findall('confirmatory',doc,re.I))==1 and r'confirmatory\_splits.json' in doc
    assert 'conflicting timestamps in Addendum 4' in doc and ' & same ' not in doc
    assert doc.count('releases/tag/v2.0.3')==2
    assert '1.11--1.18 for Egyptian' in doc
    for part in [next(line for line in doc.splitlines() if line.startswith(r'\abstract{')),doc.split(r'\label{conclusions}')[1].split(r'\supplementary{')[0]]:
        for x in ('For the Moroccan and Syrian versions',r'17--33\%',r'65.7--71.5\%'):
            assert x in part, x
    print('R3 checks passed for the stored files, 260 displayed entries in A3 and A4, primary ranges, interval counts, Holm counts and correction summary.')

if __name__=='__main__':
    main()
