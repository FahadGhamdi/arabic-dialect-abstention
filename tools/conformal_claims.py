"""Extract manuscript claim values from verified correction outputs only.

This is a review aid, not an automatic interpretation or manuscript editor.
No expected significance counts or preferred effect direction are imposed.
"""
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
from corrected_inputs import ROOT,result_path

def span(values):
    x=np.asarray(values,float);return {'min':float(x.min()),'max':float(x.max())}
def main():
    p2=pd.read_csv(result_path('confirm/P2_conformal.csv'))
    sens=pd.read_csv(result_path('sens/S91_calibration_sensitivity.csv'))
    router=pd.read_csv(result_path('confirm/S2_variety_aware.csv'))
    own=pd.read_csv(result_path('final_audit/own_coverage_diagnostic.csv'))
    english=pd.read_csv(result_path('revision/english_contrasts.csv'))
    budget=pd.read_csv(result_path('revision/equal_budget.csv'))
    multi=pd.read_csv(result_path('revision/multiplicity.csv'))
    principal=p2[np.isclose(p2.alpha,.3)&~p2.variety.isin(['MSA','ENG'])]
    sd=sens[~sens.variety.isin(['MSA','ENG'])]
    out={}
    for name,versions in [('MAG',['MAG']),('SYR',['SYR']),('EGY',['EGY']),('Gulf',['KSA','UAE']),('MAG_SYR',['MAG','SYR'])]:
        a=principal[principal.variety.isin(versions)]
        out[name]={'loss_pp':span(-100*a.d_cov),'own_size_ratio':span(a.size_ratio),
            'own_size_increase_percent':span(100*(a.size_ratio-1)),
            'own_coverage':span(a.cov_ownthr)}
    out['P2_primary']={'negative_gaps':int((principal.d_cov<0).sum()),
        'fixed_intervals_below_zero':int((principal.d_cov_hi<0).sum()),
        'double_intervals_below_zero':int((sd.p2_dcov_hi_rs<0).sum()),
        'double_size_intervals_exclude_one':int(((sd.p2_szr_lo_rs>1)|(sd.p2_szr_hi_rs<1)).sum()),
        'size_interval_width_ratio':span(sd.p2_szr_width_ratio),
        'coverage_interval_width_ratio':span(sd.p2_dcov_width_ratio)}
    sec=p2[np.isclose(p2.alpha,.1)&~p2.variety.isin(['MSA','ENG'])]
    out['alpha_010']={'max_abs_gap_pp':float(100*sec.d_cov.abs().max()),
        'fixed_intervals_include_zero':int(((sec.d_cov_lo<=0)&(sec.d_cov_hi>=0)).sum())}
    rr=router[np.isclose(router.alpha,.3)&(router.variety=='MAG')]
    out['router_MAG']={method:{'coverage':span(a.coverage),'size':span(a.set_size)} for method,a in rr.groupby('method')}
    pivot=rr.pivot(index='model',columns='method',values='coverage')
    gains=100*(pivot.text_router-pivot.msa_only)/(pivot.oracle-pivot.msa_only)
    out['router_recovered_gain_percent']={'range':span(gains),'by_model':gains.to_dict()}
    a=own[(own.model=='ALLaM-7B-Instruct-preview')&(own.variety=='MAG')]
    assert len(a)==1;out['ALLaM_MAG_conditional']=a.iloc[0].to_dict()
    en=english[(english.variety=='ENG')&(english.metric=='conformal_coverage')]
    out['ENG_minus_MSA_coverage']={'gap_pp':span(100*en.difference),'intervals_above_zero':int((en.lo>0).sum())}
    b=budget[(budget.variety=='MAG')&(budget.budget==700)&np.isclose(budget.alpha,.3)]
    out['budget700_MAG']={method:{'coverage':span(a.coverage),'size':span(a.set_size)} for method,a in b.groupby('method')}
    out['joint_Holm_rejections']=multi[multi.p_holm_40<.05].groupby('metric').size().to_dict()
    out['review_required']='Use these values to review each linked statement; do not infer unchanged conclusions from a small point-estimate change.'
    p=ROOT.parent/'audit/CONFORMAL_CLAIM_VALUES.json';p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out,indent=2)+'\n');print(p)

if __name__=='__main__':main()
