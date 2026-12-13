"""One bounded local CPU worker; never launch automatically while on battery."""
from pathlib import Path
import argparse,fcntl,json,os,subprocess,sys,time,hashlib
from conformal_common import ROOT,OUT,guard

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['core','router','revision','validity','verify','all'],required=True)
    ap.add_argument('--text-input',type=Path);a=ap.parse_args();guard(time_limit=7200)
    OUT.mkdir(parents=True,exist_ok=True);workspace=ROOT.parents[2]
    handles=[]
    for path in [OUT/'phase.lock',workspace/'runs/pilot/gpu.lock']:
        path.parent.mkdir(parents=True,exist_ok=True);handle=path.open('a+')
        fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);handles.append(handle)
    stages=['core','router','revision','validity','verify'] if a.stage=='all' else [a.stage]
    if 'verify'!=a.stage and (OUT/'VERIFIED_OUTPUTS.json').exists():
        (OUT/'VERIFIED_OUTPUTS.json').rename(OUT/f'VERIFIED_OUTPUTS.previous.{time.time_ns()}.json')
    inputs=[ROOT/'docs/CONFORMAL_CONSISTENCY_CORRECTION.txt',ROOT/'data/confirmatory_splits.json']
    inputs+=sorted((ROOT/'tools').glob('conformal_*.py'))
    inputs+=sorted((ROOT/'results').glob('*scores_*.csv'))
    inputs += [ROOT/'tools/run_conformal_correction.py',ROOT/'data/aradice_splits.json',
        ROOT/'data/ifm_excluded.json',ROOT/'results/fidelity.csv',ROOT/'results/revision/resampling_indices.npz',
        ROOT/'results/audit_recomputed/ratings_session1_400.csv']
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    (OUT/'INPUT_MANIFEST.json').write_text(json.dumps(hashes,indent=2)+'\n')
    began=time.monotonic();jobs=[]
    (OUT/'RUN_STATUS.json').write_text(json.dumps({'jobs':jobs,'complete':False,'requested_stages':stages},indent=2)+'\n')
    for stage in stages:
        guard(time_limit=7200);script=ROOT/'tools'/f'conformal_{stage}.py'
        cmd=[sys.executable,str(script)]
        if stage=='router' and a.text_input:cmd+=['--text-input',str(a.text_input.resolve())]
        start=time.monotonic();remaining=7200-(start-began)
        if remaining<=0:raise RuntimeError('TWO_HOUR_TOTAL_CAP')
        logfile=OUT/f'{stage}.log'
        with logfile.open('w') as log:
            p=subprocess.Popen(cmd,cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=log,stderr=subprocess.STDOUT)
            try:
                while p.poll() is None:
                    time.sleep(2);guard(time_limit=7200)
                    if time.monotonic()-start>min(3600,remaining):raise RuntimeError('STAGE_TIME_CAP')
            except BaseException as error:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait()
                (OUT/'RUN_STATUS.json').write_text(json.dumps({'jobs':jobs,'complete':False,
                    'interrupted_stage':stage,'reason':str(error)},indent=2)+'\n')
                raise
        result={'stage':stage,'returncode':p.returncode,'seconds':time.monotonic()-start,'log':str(logfile.relative_to(ROOT))}
        jobs.append(result);(OUT/'RUN_STATUS.json').write_text(json.dumps({'jobs':jobs,'complete':False},indent=2)+'\n')
        print(json.dumps(result),flush=True)
        if p.returncode:raise SystemExit('Stage failed; inspect '+str(logfile))
    (OUT/'RUN_STATUS.json').write_text(json.dumps({'jobs':jobs,'complete':a.stage=='all','new_model_inference':False},indent=2)+'\n')

if __name__=='__main__':main()
