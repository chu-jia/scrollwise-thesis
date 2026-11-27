# Post hoc analyses (13)-(15) added after external feedback on the complete draft (thesis Section "Statistical analysis"). Usage: python 18_progression_sensitivity_mediation.py <project folder>
# Recomputes the interval-based progression rate from the MobileCoach export (same rule as 06_posthoc_and_report_numbers.R),
# then runs the manipulation-check sensitivity analyses and the exploratory mediation (5,000 bootstrap resamples, seed 20261120).
import sys, zipfile, io, re, os
import pandas as pd, numpy as np
root=sys.argv[1]
OUT=root+'/05_output/tables/'
# all printed results are also written to 05_output/tables/18_progression_sensitivity_mediation.txt
class Tee:
    def __init__(self,*s): self.s=s
    def write(self,x):
        for s in self.s: s.write(x)
    def flush(self):
        for s in self.s: s.flush()
_log=open(OUT+'18_progression_sensitivity_mediation.txt','w',encoding='utf-8'); sys.stdout=Tee(sys.__stdout__,_log)
RES=[]   # rows of 05_output/tables/18_progression_sensitivity_mediation.csv
z=zipfile.ZipFile(root+'/01_raw_data/mobilecoach_analytics_export.zip')
dlg=pd.read_csv(io.BytesIO(z.read('dialog-messages-list.csv')),sep=';',dtype=str,keep_default_na=False)
a=pd.read_csv(root+'/03_derived_data/scrollwise_analysis_data.csv')
# study_id <-> MobileCoach ID without Prolific IDs. Created once from the identifiable key, so that the
# script still runs after the key has been deleted as required by the ethics approval.
MAP=root+'/03_derived_data/study_id_mc_id_map.csv'
if not os.path.exists(MAP):
    pd.read_csv(root+'/03_derived_data/KEY_prolific_to_study_id_DO_NOT_SHARE.csv',dtype=str)[['study_id','mc_id']].to_csv(MAP,index=False)
k=pd.read_csv(MAP,dtype=str)[['study_id','mc_id']]
a=a.merge(k,on='study_id')
dlg=dlg[dlg['Participant ID'].isin(a.mc_id)].copy(); dlg['Order']=dlg['Order'].astype(int)
rows=[]
for pid,g in dlg.groupby('Participant ID'):
    g=g.sort_values('Order').reset_index(drop=True)
    heads=[i for i,m in enumerate(g.Message) if re.match(r'^Chapter [0-9] of 4',m)]
    assert len(heads)==4
    idx=[h+2 for h in heads]
    sec=sum((float(g.loc[i,'Answer Received Timestamp'])-float(g.loc[i,'Sent Timestamp']))/1000 for i in idx)
    words=sum(len(g.loc[i,'Message'].split()) for i in idx)
    rows.append((pid,sec,words))
r=pd.DataFrame(rows,columns=['mc_id','sec','words'])
a=a.merge(r,on='mc_id'); a['rate']=a.words/(a.sec/60)
for c in ['narrative','didactic']:
    s=a[a.condition==c]; print(c,len(s),s.words.median(),round(s.sec.median(),1),round(s.rate.median(),1),(s.rate>600).sum())
from scipy import stats
d=a[['study_id','condition','pilot','manipulation_check','FA','comp_total_correct','sec','words','rate']].copy()
print(d.manipulation_check.value_counts(dropna=False).to_dict(), pd.crosstab(d.manipulation_check,d.condition).to_dict())
def welch(x,y):
    t,p=stats.ttest_ind(x,y,equal_var=False)
    vx,vy=x.var(ddof=1)/len(x),y.var(ddof=1)/len(y); se=np.sqrt(vx+vy)
    df=(vx+vy)**2/(vx**2/(len(x)-1)+vy**2/(len(y)-1)); diff=x.mean()-y.mean()
    tc=stats.t.ppf(.975,df); 
    # TOST +-0.4
    p_lo=1-stats.t.cdf((diff+0.4)/se,df); p_hi=stats.t.cdf((diff-0.4)/se,df)
    sp=np.sqrt(((len(x)-1)*x.var(ddof=1)+(len(y)-1)*y.var(ddof=1))/(len(x)+len(y)-2))
    g=diff/sp*(1-3/(4*(len(x)+len(y))-9))
    return dict(nN=len(x),nD=len(y),diff=round(diff,3),lo=round(diff-tc*se,3),hi=round(diff+tc*se,3),t=round(t,2),df=round(df,1),p=round(p,4),tost_p=round(max(p_lo,p_hi),4),g=round(g,2))
N=d[d.condition=='narrative']; D=d[d.condition=='didactic']
def rec(analysis,outcome,res,**extra):
    res={k:(v.item() if hasattr(v,'item') else v) for k,v in res.items()}; extra={k:(round(v.item(),4) if hasattr(v,'item') else v) for k,v in extra.items()}
    print(analysis,outcome,res,extra if extra else '')
    RES.append(dict(analysis=analysis,outcome=outcome,**res,**extra))
rec('all participants','FA',welch(N.FA,D.FA)); rec('all participants','comprehension',welch(N.comp_total_correct,D.comp_total_correct))
match={'narrative':'story','didactic':'lessons'}
storylab=[v for v in d.manipulation_check.unique() if isinstance(v,str) and 'stor' in v.lower()]
print('story label',storylab)
s1=d[~((d.condition=='didactic')&(d.manipulation_check.isin(storylab)))]
N1=s1[s1.condition=='narrative']; D1=s1[s1.condition=='didactic']
rec('(13) without Didactic participants who chose story','FA',welch(N1.FA,D1.FA)); rec('(13) without Didactic participants who chose story','comprehension',welch(N1.comp_total_correct,D1.comp_total_correct),mw_p=stats.mannwhitneyu(N1.comp_total_correct,D1.comp_total_correct).pvalue)
ok=((d.condition=='narrative')&d.manipulation_check.isin(storylab))|((d.condition=='didactic')&(d.manipulation_check=='lessons'))
s2=d[ok]; N2=s2[s2.condition=='narrative']; D2=s2[s2.condition=='didactic']
rec('(13) only participants whose check matched','FA',welch(N2.FA,D2.FA)); rec('(13) only participants whose check matched','comprehension',welch(N2.comp_total_correct,D2.comp_total_correct),mw_p=stats.mannwhitneyu(N2.comp_total_correct,D2.comp_total_correct).pvalue)
# didactic story-choosers vs other didactic
Ds=D[D.manipulation_check.isin(storylab)]; Do=D[~D.manipulation_check.isin(storylab)]
print('Didactic story-choosers FA',round(Ds.FA.mean(),2),'others',round(Do.FA.mean(),2),'comp',round(Ds.comp_total_correct.mean(),2),round(Do.comp_total_correct.mean(),2))
# mediation
rng=np.random.default_rng(20261120)
X=(d.condition=='narrative').astype(float).values; M=np.log(d.rate.values); Y=d.comp_total_correct.values.astype(float)
def ols(y,cols):
    A=np.column_stack([np.ones(len(y))]+cols); b,*_=np.linalg.lstsq(A,y,rcond=None); return b,A
def est(X,M,Y):
    a=ols(M,[X])[0][1]; b=ols(Y,[X,M])[0]; c=ols(Y,[X])[0][1]; return a,b[2],b[1],c,a*b[2]
a_,b_,cp,c,ind=est(X,M,Y)
B=[]
n=len(X)
for _ in range(5000):
    i=rng.integers(0,n,n); B.append(est(X[i],M[i],Y[i]))
B=np.array(B)
ci=lambda k: tuple(np.round(np.percentile(B[:,k],[2.5,97.5]),3))
print('a',round(a_,3),ci(0),'b',round(b_,3),ci(1),"c'",round(cp,3),ci(2),'c',round(c,3),ci(3),'ind',round(ind,3),ci(4),'prop',round(ind/c,2))
for nm,val,k in [('a (condition -> log rate)',a_,0),('b (log rate -> comprehension)',b_,1),("c' (direct)",cp,2),('c (total)',c,3),('indirect a*b',ind,4)]:
    RES.append(dict(analysis='(14) mediation through the log progression rate',outcome=nm,estimate=round(val,3),boot_lo=ci(k)[0],boot_hi=ci(k)[1]))
# b within narrative only and didactic only (OLS slope of comp on lograte)
for cond in ['narrative','didactic']:
    s=d[d.condition==cond]; bb=ols(s.comp_total_correct.values.astype(float),[np.log(s.rate.values)])[0][1]; print(cond,'slope',round(bb,3))
# standard errors b from OLS
b,A=ols(Y,[X,M]); res=Y-A@b; s2=res@res/(n-3); cov=s2*np.linalg.inv(A.T@A); print('b se',round(np.sqrt(cov[2,2]),3),'p',round(2*(1-stats.t.cdf(abs(b[2]/np.sqrt(cov[2,2])),n-3)),4))
print('cprime p',round(2*(1-stats.t.cdf(abs(b[1]/np.sqrt(cov[1,1])),n-3)),4))
XM=X*(M-M.mean())
b,A=ols(Y,[X,M-M.mean(),XM]); res=Y-A@b; s2=res@res/(n-4); cov=s2*np.linalg.inv(A.T@A)
print('interaction b',round(b[3],3),'p',round(2*(1-stats.t.cdf(abs(b[3]/np.sqrt(cov[3,3])),n-4)),3))
# a path p
b,A=ols(M,[X]); res=M-A@b; s2=res@res/(n-2); cov=s2*np.linalg.inv(A.T@A); print('a p',2*(1-stats.t.cdf(abs(b[1]/np.sqrt(cov[1,1])),n-2)))
# excluding pilot
s=d[d.pilot==0]; Xs=(s.condition=='narrative').astype(float).values; print('no pilot ind',round(est(Xs,np.log(s.rate.values),s.comp_total_correct.values.astype(float))[4],3), len(s))
# (15) comprehension without Narrative participants above 600 tokens per minute
Nk=N[N.rate<=600]
rec('(15) without Narrative participants above 600 tokens/min','comprehension',welch(Nk.comp_total_correct, D.comp_total_correct),n_excluded=int((N.rate>600).sum()),excluded_mean=round(N[N.rate>600].comp_total_correct.mean(),2))
pd.DataFrame(RES).to_csv(OUT+'18_progression_sensitivity_mediation.csv',index=False)
print('written: 05_output/tables/18_progression_sensitivity_mediation.csv')
