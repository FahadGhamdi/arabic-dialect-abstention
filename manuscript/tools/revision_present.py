#!/usr/bin/env python3
"""Generate revision tables and plots from archived/revision CSV files, never observations in layout code."""
from pathlib import Path
import json,sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from corrected_inputs import result_path
ROOT=Path(__file__).resolve().parents[1]; SRC=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'manuscript'
GEN=SRC/'generated'; FIG=SRC/'figures'; GEN.mkdir(exist_ok=True);FIG.mkdir(exist_ok=True)
M=['ALLaM-7B-Instruct-preview','Fanar-1-9B','Qwen3-8B-Base','gemma-2-9b']; MN=['ALLaM','Fanar','Qwen3','Gemma-2-9B']
V=['MSA','EGY','SYR','KSA','UAE','MAG','ENG']; D=['MAG','SYR','EGY','KSA','UAE']; COL=dict(zip(V,['#111111','#2379c7','#df652d','#248337','#7451aa','#d34343','#777777']));MK=dict(zip(V,['s','o','D','^','v','P','x']))
plt.rcParams.update({'font.size':9,'axes.titlesize':10,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,'ps.fonttype':42,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
USED_INPUTS=set()
def rd(f):
    p=result_path(f);USED_INPUTS.add(p);return pd.read_csv(p)
def finish(f,name):f.savefig(FIG/(name+'.pdf'),bbox_inches='tight');f.savefig(FIG/(name+'.png'),dpi=180,bbox_inches='tight');plt.close(f)
def sty(ax):ax.grid(alpha=.2,lw=.6);ax.set_axisbelow(True)
def title(ax,i):ax.set_title(f'({chr(97+i)}) {MN[i]}',loc='left',pad=8)
TABLE_META={'main_operating': '1,420 test keys per version, 808 calibration keys. Point estimates only here; no tests or multiplicity adjustment in this table.', 'main_discrimination': '1,420 test keys per version; pointwise 95\\% paired key-bootstrap intervals (2,000 replicates), calibration fixed; no multiplicity adjustment.', 'revision_english': '1,420 test keys per version; pointwise 95\\% paired key-bootstrap intervals (2,000 replicates), calibration fixed; no multiplicity adjustment.', 'revision_budget': '1,420 fixed test keys per version; 1,000 calibration draws at each stated row budget. Bracketed ranges are 2.5th--97.5th percentiles across calibration draws, not sampling confidence intervals. No hypothesis tests or multiplicity adjustment.', 'revision_budget_macro': '1,420 fixed test keys per version; 1,000 calibration draws at each stated budget. Ranges are calibration-draw percentiles, not sampling confidence intervals; no hypothesis tests or multiplicity adjustment.', 'revision_sharpness': '1,420 MSA test keys per model. Descriptive point estimates; no confidence intervals or hypothesis tests.', 'revision_ties': 'Each of the 112 selections across four targets used 808 calibration keys. Descriptive counts and risks, without intervals, tests or multiplicity adjustment.', 'revision_multiplicity': 'Each contrast uses 1,420 paired test keys. The table reports adjusted p-values without confidence intervals.', 'revision_domain_accuracy': 'Per-version test-key counts: STEM 315, humanities 361, social sciences 356, other 388. Pointwise 95\\% within-stratum paired key-bootstrap intervals (2,000 replicates), original calibration fixed; no multiplicity adjustment.', 'revision_domain_answered_fraction': 'Per-version test-key counts: STEM 315, humanities 361, social sciences 356, other 388. Pointwise 95\\% within-stratum paired key-bootstrap intervals (2,000 replicates), original calibration fixed; no multiplicity adjustment.', 'revision_tokens': 'Row counts identify the retained scoring/generation records for each run. Descriptive accounting totals, not confidence intervals or hypothesis tests.'}
def table(name,caption,head,rows,widths=None,note='',long=False):
    caption += ' '+TABLE_META[name]
    cols='l'+'r'*(len(head)-1) if widths is None else '@{}'+''.join(r'>{\raggedright\arraybackslash}p{'+r'\dimexpr '+str(w/sum(widths))+r'\textwidth-'+str(6*(len(widths)-1)/len(widths))+r'pt\relax}' for w in widths)+'@{}'
    body='\n'.join(' & '.join(map(str,row))+(r' \\*' if long and (i<2 or i==len(rows)-2) else r' \\') for i,row in enumerate(rows))
    if long:
        s=r'\begingroup\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.12}'+'\n'+r'\begin{longtable}{'+cols+'}\n'+r'\caption{'+caption+r'}\label{tab:'+name+r'}\\'+'\n'+r'\toprule '+' & '.join(head)+r' \\ \midrule\endfirsthead'+'\n'+r'\multicolumn{'+str(len(head))+r'}{l}{Table~\thetable\ (continued)}\\\toprule '+' & '.join(head)+r' \\ \midrule\endhead'+'\n'+r'\bottomrule\endlastfoot'+'\n'+body+'\n'+r'\end{longtable}\endgroup'+'\n'
    else:
        s=r'\begin{table}[!htbp]\footnotesize\setlength{\tabcolsep}{2.8pt}\renewcommand{\arraystretch}{1.14}'+'\n'+r'\caption{'+caption+r'}\label{tab:'+name+'}\n'+r'\centering\begin{tabular}{'+cols+'}\n'+r'\toprule '+' & '.join(head)+r' \\ \midrule'+'\n'+body+'\n'+r'\bottomrule\end{tabular}'+'\n'+(r'\par\smallskip\raggedright '+note+'\n' if note else '')+r'\end{table}'+'\n'
    (GEN/(name+'.tex')).write_text(s)
def f(x):return f'{x:.3f}'
def ci(x,lo,hi,scale=1):return '$'+f'{scale*x:.3f}'+r'\;['+f'{scale*lo:.3f}'+', '+f'{scale*hi:.3f}'+']$'

s4=rd('confirm/S4_operational_selective.csv');s4=s4[np.isclose(s4.target_risk,.2)]
d4=rd('diag/D4_variety_threshold.csv');d4=d4[np.isclose(d4.target_risk,.2)]
p2=rd('confirm/P2_conformal.csv');p2=p2[np.isclose(p2.alpha,.3)]
se=rd('sens/S91_calibration_sensitivity.csv')
handles=[Line2D([],[],marker=MK[v],color=COL[v],ls='none',mfc='white' if v=='MSA' else COL[v],label=v) for v in V]
for what in ['transfer','adaptation']:
    fig,axes=plt.subplots(2,2,figsize=(7.2,5.9),sharex=True,sharey=True)
    for i,(ax,m) in enumerate(zip(axes.ravel(),M)):
        title(ax,i);sty(ax);ax.axhline(.2,ls='--',color='.35',lw=.8)
        if what=='transfer':
            ss=s4[s4.model==m].set_index('variety')
            for v in V:
                r=ss.loc[v];ax.errorbar(r.answered,r.realised_risk,xerr=[[r.answered-r.ans_lo],[r.ans_hi-r.answered]],yerr=[[r.realised_risk-r.risk_lo],[r.risk_hi-r.realised_risk]],fmt=MK[v],color=COL[v],mfc='white' if v=='MSA' else COL[v],markersize=5.5,elinewidth=.8,capsize=0)
            ax.text(.98,.97,f'$\\tau_{{MSA}}={ss.tau.iloc[0]:.3f}$',transform=ax.transAxes,ha='right',va='top',fontsize=8)
            ax.set_xlim(.25,.83);ax.set_ylim(.07,.37)
        else:
            ss=d4[d4.model==m].set_index('variety');b=ss.loc['MSA']
            ax.plot(b.answered_msa_at_msa_thr,b.realised_risk_msa_thr,'s',mfc='white',mec='black',ms=6)
            for v in D:
                r=ss.loc[v];x0,y0=r.answered_msa_thr,r.realised_risk_msa_thr;x1,y1=r.answered_v_thr,r.realised_risk_v_thr
                ax.annotate('',xy=(x1,y1),xytext=(x0,y0),arrowprops=dict(arrowstyle='->',color=COL[v],lw=.9,shrinkA=3,shrinkB=3))
                ax.plot(x0,y0,MK[v],mfc='white',mec=COL[v],ms=5.5);ax.plot(x1,y1,MK[v],mfc=COL[v],mec=COL[v],ms=5.5)
                ax.errorbar(x1,y1,yerr=[[y1-r.risk_lo],[r.risk_hi-y1]],fmt='none',ecolor=COL[v],elinewidth=.8)
            ax.set_xlim(.15,.7);ax.set_ylim(.10,.37)
        if i>=2:ax.set_xlabel('Answered fraction')
        if i%2==0:ax.set_ylabel('Risk among answered items')
    fig.legend(handles=handles if what=='transfer' else handles[:-1],loc='lower center',ncol=7,frameon=False,bbox_to_anchor=(.5,.01))
    fig.tight_layout(rect=(0,.065,1,1),h_pad=2,w_pad=2)
    finish(fig,'fig1_s4_transfer' if what=='transfer' else 'fig2_d4_adaptation')

fig,axes=plt.subplots(2,4,figsize=(7.2,4.7),sharey=True)
for i,m in enumerate(M):
    a=p2[p2.model==m].set_index('variety');b=se[se.model==m].set_index('variety')
    for row in range(2):
        ax=axes[row,i];sty(ax);ax.axvline(0 if row==0 else 1,ls='--',color='.35',lw=.8)
        for y,v in enumerate(D[::-1]):
            if row==0: x=a.loc[v,'cov_msathr']-a.loc['MSA','cov_msathr'];lo,hi=a.loc[v,['d_cov_lo','d_cov_hi']];l2,h2=b.loc[v,['p2_dcov_lo_rs','p2_dcov_hi_rs']];scale=100
            else:x=a.loc[v,'size_ratio'];lo,hi=a.loc[v,['size_ratio_lo','size_ratio_hi']];l2,h2=b.loc[v,['p2_szr_lo_rs','p2_szr_hi_rs']];scale=1
            ax.plot(np.array([l2,h2])*scale,[y,y],color=COL[v],lw=1);ax.plot(np.array([lo,hi])*scale,[y,y],color=COL[v],lw=3);ax.plot(x*scale,y,'o',mfc='white',mec=COL[v],ms=4)
        ax.set_yticks(range(5),D[::-1]);ax.set_ylim(-.5,4.8)
        if row==0:title(ax,i);ax.set_xlim(-17,1);ax.set_xlabel('Coverage gap (pp)')
        else:ax.set_xlim(.98,1.50);ax.set_xlabel('Set-size ratio')
fig.legend([Line2D([],[],color='.3',lw=3),Line2D([],[],color='.3',lw=1)],['Calibration fixed','Calibration and test resampled'],loc='lower center',ncol=2,frameon=False)
fig.tight_layout(rect=(0,.07,1,1),w_pad=.7,h_pad=2);finish(fig,'fig3_p2_conformal')

rows=[]
for v in D:
    for metric,col in [('Answered','answered'),('Risk','realised_risk')]:rows.append([v if metric=='Answered' else '',metric]+[format(s4[(s4.model==m)&(s4.variety==v)].iloc[0][col],'.4f' if metric=='Risk' and v=='KSA' and m=='Qwen3-8B-Base' else '.3f') for m in M])
table('main_operating','Primary analysis, specified locally before analysis: observed operating points at the MSA threshold targeting risk 0.20. Intervals and paired differences appear in Tables~\\ref{tab:s4answers} and~\\ref{tab:s4risk}.',['Version','Measure']+MN,rows,note='MAG: Moroccan; SYR: Syrian; EGY: Egyptian; KSA: Saudi; UAE: Emirati. Answered is the fraction of all test questions accepted; risk is the error fraction among accepted questions. Moroccan results are available only in DAMM.')
dis=rd('diag/D1_D2_discrimination.csv');print('Discrimination columns:',list(dis.columns))
rows=[]
for v in D:
    vals=[]
    for m in M:
        r=dis[(dis.model==m)&(dis.variety==v)].iloc[0]
        vals.append(ci(r.d_auroc,r.d_auroc_lo,r.d_auroc_hi))
    rows.append([v]+vals)
table('main_discrimination','Exploratory analysis: paired AUROC differences from MSA, with pointwise 95\\% intervals. Confidence is the renormalised option-letter maximum probability.',['Version']+MN,rows)

eng=rd('revision/english_contrasts.csv');rows=[]
for m,mn in zip(M,MN):
    for metric,label in [('accuracy','Accuracy'),('auroc','AUROC'),('answered_fraction','Answered'),('selective_risk','Risk'),('conformal_coverage','Coverage')]:
        r=eng[(eng.model==m)&(eng.variety=='ENG')&(eng.metric==metric)].iloc[0];rows.append([mn,label,ci(r.difference,r.lo,r.hi)])
table('revision_english','Exploratory analysis added in revision: English minus MSA on the same 1,420 keys, with pointwise paired bootstrap intervals. The MSA threshold/quantile is fixed; prompt language differs between English and Arabic.',['Model','Measure','ENG minus MSA [95\\% interval]'],rows,long=True)
eb=rd('revision/equal_budget.csv');rows=[]
for m,mn in zip(M,MN):
    for method,label in [('MSA_row_budget','MSA, 700 keys'),('MSA_matched_keys','MSA, 100 keys'),('Pooled','Pooled, 100 keys'),('Oracle','True label, 100 keys')]:
        r=eb[(eb.model==m)&(eb.method==method)&(eb.budget==700)&(eb.alpha==.3)&(eb.variety=='MAG')].iloc[0]
        rows.append([mn,label,str(r.rows),ci(r.coverage,r.coverage_draw_lo,r.coverage_draw_hi),ci(r.set_size,r.size_draw_lo,r.size_draw_hi)])
table('revision_budget','Exploratory analysis added in revision: Moroccan coverage and set size at nominal target 0.70. Means and central 95\\% ranges over 1,000 calibration subsamples; test items fixed. These ranges measure calibration-draw variation, not test-population confidence.',['Model','Policy / distinct keys','Rows','Coverage [draw range]','Size [draw range]'],rows,widths=[.14,.18,.06,.25,.25],long=True)
rows=[]
for m,mn in zip(M,MN):
    for method,label in [('MSA_row_budget','MSA, 700 keys'),('MSA_matched_keys','MSA, 100 keys'),('Pooled','Pooled, 100 keys'),('Oracle','True label, 100 keys')]:
        r=eb[(eb.model==m)&(eb.method==method)&(eb.budget==700)&(eb.alpha==.3)&(eb.variety=='DIALECT_MACRO')].iloc[0]
        rows.append([mn,label,str(r.rows),ci(r.coverage,r.coverage_draw_lo,r.coverage_draw_hi),ci(r.set_size,r.size_draw_lo,r.size_draw_hi)])
table('revision_budget_macro','Exploratory analysis added in revision: equally weighted mean across the five dialect versions at nominal coverage 0.70. The row budgets and 1,000-draw interpretation match Table~\\ref{tab:revision_budget}.',['Model','Policy / distinct keys','Rows','Coverage [draw range]','Size [draw range]'],rows,widths=[.14,.18,.06,.25,.25],long=True)
styles={'MSA_row_budget':('MSA-only, 700 rows','#555555','s','-'),'MSA_matched_keys':('MSA-only, 100 rows','#aaaaaa','x',':'),'Pooled':('Pooled, 700 rows','#2379c7','o','-'),'Oracle':('True label, 700 rows','#d34343','D','-')}
fig,axes=plt.subplots(2,2,figsize=(7.2,5.9),sharex=True,sharey=True)
for i,(ax,m) in enumerate(zip(axes.ravel(),M)):
    title(ax,i);sty(ax)
    for method,(label,col,marker,ls) in styles.items():
        a=eb[(eb.model==m)&(eb.budget==700)&(eb.variety=='MAG')&(eb.method==method)].sort_values('alpha')
        ax.plot(a.set_size,a.coverage,color=col,marker=marker,ms=3,lw=1,ls=ls,label=label)
    ax.axhline(.7,color='.5',ls='--',lw=.7)
    if i>=2:ax.set_xlabel('Mean set size')
    if i%2==0:ax.set_ylabel('Mean achieved coverage')
fig.legend(*axes[0,0].get_legend_handles_labels(),ncol=2,loc='lower center',frameon=False);fig.tight_layout(rect=(0,.1,1,1));finish(fig,'revision_budget_frontier')

ab=rd('revision/version_operating_points.csv');fig,axes=plt.subplots(2,2,figsize=(7.2,5.9),sharex=True,sharey=True)
for i,(ax,m) in enumerate(zip(axes.ravel(),M)):
    title(ax,i);sty(ax)
    for metric,label,color,mark in [('accuracy','Accuracy','#222222','o'),('answered_fraction','Answered fraction','#2379c7','s'),('conformal_coverage','Set coverage','#d34343','D')]:
        a=ab[(ab.model==m)&(ab.metric==metric)].set_index('variety').loc[['ENG','MSA','EGY','KSA','UAE','SYR','MAG']]
        ax.plot(range(7),a.value,marker=mark,ls='none',color=color,ms=4,label=label)
    ax.set_xticks(range(7),['ENG','MSA','EGY','KSA','UAE','SYR','MAG'],rotation=45);ax.set_ylim(.2,.9)
    if i%2==0:ax.set_ylabel('Observed fraction')
fig.legend(*axes[0,0].get_legend_handles_labels(),loc='lower center',ncol=3,frameon=False);fig.tight_layout(rect=(0,.065,1,1));finish(fig,'revision_english_comparison')

dom=rd('revision/discipline.csv');rows=[]
for g,part in dom.groupby('discipline',sort=False):
    for v in D:
        for met,lab in [('accuracy','Accuracy'),('answered_fraction','Answered')]:
            a=part[(part.variety==v)&(part.metric==met)].set_index('model');rows.append([g if v==D[0] and met=='accuracy' else '',str(int(a.n.iloc[0])),v,lab]+[ci(a.loc[m,'difference'],a.loc[m,'lo'],a.loc[m,'hi']) for m in M])
# Two separate panels improve readability instead of eight compressed columns.
for met,lab in [('accuracy','accuracy'),('answered_fraction','answered fraction')]:
    rows=[]
    for g,part in dom[dom.metric==met].groupby('discipline',sort=False):
        for v in D:
            a=part[part.variety==v].set_index('model');rows.append([g if v==D[0] else '',str(int(a.n.iloc[0])),v]+[ci(a.loc[m,'difference'],a.loc[m,'lo'],a.loc[m,'hi']).replace(r'\;[',r'$\newline{\scriptsize$[').replace(']$',r']$}') for m in M])
    table('revision_domain_'+met,'Exploratory analysis added in revision: '+lab+' differences from MSA within discipline, with pointwise paired 95\\% intervals. Global thresholds are unchanged.',['Discipline','n','Var.']+MN,rows,widths=[.13,.05,.075,.18625,.18625,.18625,.18625],long=True)
sh=rd('revision/sharpness.csv');rows=[]
for m,mn in zip(M,MN):
    r=sh[sh.model==m].iloc[0];rows.append([mn]+[f(r[k]) for k in ['mean_confidence','median_confidence','fraction_above_090','mean_entropy_nats','accuracy']])
table('revision_sharpness','Exploratory analysis added in revision: MSA confidence distributions on the same test keys. Entropy uses the four renormalised option probabilities, in nats. These are checkpoint comparisons, not estimates of a tuning effect.',['Model','Mean','Median','$p_{\\max}>0.90$','Entropy','Accuracy'],rows)
co=rd('revision/compute_accounting.csv');rows=[]
for m,mn in zip(M,MN):
    a=co[co.model==m].set_index('stage'); rows.append([mn,f'{int(a.loc["main","input_tokens"]):,}',f'{int(a.loc["rotation","input_tokens"]):,}',f'{int(a.loc["aradice","input_tokens"]):,}',f'{int(a.loc["G1","output_tokens"]):,}',f'{int(a.loc["G2","output_tokens"]):,}' if 'G2' in a.index else '--'])
table('revision_tokens','Recorded token accounting, added in revision. Input counts exclude padding and follow truncation; output counts use the stored non-pad counter and exclude EOS when it shares the pad identifier. These are not billed-token totals.',['Model','Main input','Rotation input','AraDiCE input','Raw output','Chat output'],rows,note='Per model: 18,424 main scoring records, 14,000 rotation scoring records, 6,000 AraDiCE scoring records, and 3,500 raw-prompt generations. Chat generation has 3,500 records for ALLaM only. Historical development counts are supplied in the CSV.')
tt=rd('revision/threshold_details.csv');rows=[]
for r in tt[tt.extra_accepted>0].itertuples():
    rows.append([MN[M.index(r.model)],r.variety,f'{r.target:.2f}',str(r.prefix_n),str(r.accepted_n),f'{r.prefix_risk:.4f}',f'{r.threshold_risk:.4f}'])
table('revision_ties','Exploratory reconstruction of calibration thresholds. In four cases, accepting all boundary ties extends the qualifying prefix. The original stored thresholds give five exceedances. Tables~\\ref{tab:tie_reconciliation} and~\\ref{tab:tie_sensitivity} reconcile the two calculations.',['Model','Version','Target','Prefix n','Accepted n','Prefix risk','Threshold risk'],rows)
mu=rd('revision/multiplicity.csv');rows=[]
for m,mn in zip(M,MN):
    for v in D:
        a=mu[(mu.model==m)&(mu.variety==v)].set_index('metric');rows.append([mn,v]+[f'{a.loc[k,"p_holm_40"]:.4g}' for k in ['answered_fraction','conformal_coverage']])
table('revision_multiplicity','Sensitivity analysis added in revision: two-sided exact paired binary tests, Holm adjusted across the joint family of 40 contrasts. Calibration is fixed. These tests do not cover selective-risk ratios or calibration-selection uncertainty.',['Model','Version','Answered: adjusted p','Coverage: adjusted p'],rows,long=True)
# Data traceability includes every table and figure source used in this new generator.
import hashlib
files=sorted(USED_INPUTS)
(GEN/'revision_provenance.json').write_text(json.dumps({'generator':'tools/revision_present.py','source_csv_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'generated_tex_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in GEN.glob('revision*.tex')}},indent=2))
print('Revision tables and figures generated.')
