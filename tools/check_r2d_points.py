"""Read-only reconciliation of the supplied independent P2 table and R2c reference."""
from pathlib import Path
import csv,json,math,hashlib
R=Path(__file__).resolve().parents[1]
def read(p):
 with p.open(newline='') as f:return list(csv.DictReader(f))
def key(x):return x['model'],float(x['alpha']),x['variety']
a=R/'results/round2c/confirm/P2_conformal.csv';b=R/'docs/independent_review_20261210/independent_P2_points.csv'
x={key(r):r for r in read(a)};y={key(r):r for r in read(b)}
assert len(x)==len(y)==224 and x.keys()==y.keys()
cols=['cov_msathr','d_cov','size_msathr','cov_ownthr','size_ownthr','size_ratio','q_msa','q_own'];mx={};diff=[]
for col in cols:
 mx[col]=0.0
 for k in x:
  d=abs(float(x[k][col])-float(y[k][col]));mx[col]=max(mx[col],d)
  if d>1e-12:diff.append({'model':k[0],'alpha':k[1],'variety':k[2],'metric':col,'reference':float(x[k][col]),'independent':float(y[k][col]),'absolute_difference':d})
assert max(mx[c] for c in ['cov_msathr','d_cov','cov_ownthr'])<1e-12
assert len(diff)==2 and all('Qwen3' in d['model'] and d['variety']=='UAE' and d['alpha']==.30 for d in diff)
assert math.isclose(mx['size_ownthr'],1/1420,abs_tol=1e-12)
record=json.loads((R/'docs/independent_review_20261210/POINT_COMPARISON.json').read_text())
assert record['maximum_absolute_differences']==mx
assert record['differences_above_1e_12']==diff
assert record['input_sha256']==hashlib.sha256(b.read_bytes()).hexdigest()
assert record['reference_sha256']==hashlib.sha256(a.read_bytes()).hexdigest()
print(json.dumps({'matched_record':True,'rows':224,'values':len(x)*len(cols),'maximum_absolute_differences':mx,'differences_above_1e_12':diff},indent=2))
