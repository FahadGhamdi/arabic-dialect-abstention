#!/usr/bin/env python3
"""Presentation-only wrapper for preserved figure functions; no model calls."""
from pathlib import Path
import importlib.util,argparse,hashlib,json
from corrected_inputs import result_path
R=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--manuscript',type=Path,default=R/'manuscript');a=ap.parse_args();S=a.manuscript.resolve()
spec=importlib.util.spec_from_file_location('original_figures',R/'scripts/make_figures.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
original_rd=m.rd
def corrected_rd(path):
    if path=='results/sens/S91_calibration_sensitivity.csv':
        return m.pd.read_csv(result_path('sens/S91_calibration_sensitivity.csv'))
    return original_rd(path)
m.rd=corrected_rd
m.OUT=str(S/'figures');m.MNAME=dict(zip(m.M,['ALLaM','Fanar','Qwen3','Gemma-2-9B']))
original_save=m.save
def save(fig,name):
    if name=='figP1_matched_risk':
        fig.set_size_inches(5.4,3.8)
        fig.axes[0].set_xlabel('Answerable fraction at the MSA-matched risk:\ndialect version − MSA (MSA ≈ 0.50)')
        fig.tight_layout()
    if name=='figA_risk_coverage':
        for i,ax in enumerate(fig.axes):ax.set_title('('+chr(97+i)+') '+ax.get_title(loc='left'),loc='left',fontsize=8)
    original_save(fig,name)
m.save=save
m.figp1()
m.figA()
m.figC()
files=[R/'scripts/make_figures.py',result_path('sens/S91_calibration_sensitivity.csv')]
(S/'generated/round2_figure_provenance.json').write_text(json.dumps({'purpose':'Regenerate the interval-width figure from corrected outputs, and P1 and risk curves from their preserved inputs','inputs':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'outputs':{n:hashlib.sha256((S/'figures'/n).read_bytes()).hexdigest() for n in ['figC_interval_widths.pdf','figP1_matched_risk.pdf','figA_risk_coverage.pdf']}},indent=2)+'\n')
