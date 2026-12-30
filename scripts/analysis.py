"""Independent pandas rebuild of project.sql, then the analysis. Reads raw/all.pkl and raw/project.db."""
import pandas as pd, numpy as np, sqlite3, json
SEED=20261230; B=10000
rng=np.random.default_rng(SEED)
R={}
# ---------- independent rebuild (no SQL result used)
d=pd.read_pickle('raw/all.pkl')
a,b=d[d.sheet=='Year 2009-2010'],d[d.sheet=='Year 2010-2011']
b=b[~((b.ts<=a.ts.max())&b.invoice.isin(a.invoice.unique()))]
k=pd.concat([a,b]).drop(columns='sheet')
k=k[(k.country=='United Kingdom')&k.cust.notna()&(k.qty>0)&(k.price>0)&k.invoice.str.isdigit()&k.stock.str.fullmatch(r'\d{5}[A-Za-z]{0,2}')]
k=k.drop_duplicates().copy(); k['mi']=k.ts.dt.year*12+k.ts.dt.month; k['rev']=k.qty*k.price
def months(k):
    g=k.groupby(['stock','mi'])
    return pd.DataFrame({'orders':g.invoice.nunique(),'units':g.qty.sum(),'revenue':g.rev.sum()})
M=months(k)
vc=k.groupby(['stock','mi','price']).size().rename('n').reset_index().sort_values(['stock','mi','n','price'],ascending=[1,1,0,1])
M['p']=vc.drop_duplicates(['stock','mi']).set_index(['stock','mi']).price
P=M.p.where(M.orders>=10).unstack()                 # list price, only months with 10+ orders
ev,cp=[],[]
for m in range(P.columns.min()+3,P.columns.max()-1):
    q=P[list(range(m-3,m+3))].dropna(); o,n=q[m-1],q[m]
    old=((q[[m-2,m-3]].div(o,axis=0)-1).abs()<.01).all(axis=1); new=((q[[m+1,m+2]].div(n,axis=0)-1).abs()<.01).all(axis=1)
    e=q[old&new&((n/o-1).abs()>=.05)]
    if len(e):
        ev+= [(s,m,o[s],n[s]) for s in e.index]
        cp+= [(s,m) for s in q.index[((q.div(o,axis=0)-1).abs()<.01).all(axis=1)]]
E_=pd.DataFrame(ev,columns=['stock','mi','old','new']); C_=pd.DataFrame(cp,columns=['stock','mi'])
lab=lambda m:f'{(m-1)//12}-{(m-1)%12+1:02d}'
def windows(M,ids,before,after):
    U=M[['orders','units','revenue']]
    out=ids[['stock','mi']].copy().reset_index(drop=True)
    for c in U:
        T=U[c].unstack(fill_value=0)
        g=lambda s,m,rel:sum(T.at[s,m+r] if (s in T.index and m+r in T.columns) else 0 for r in rel)
        out[c+'_before']=[g(s,m,before) for s,m in zip(out.stock,out.mi)]
        out[c+'_after']=[g(s,m,after) for s,m in zip(out.stock,out.mi)]
    return out
def both(M,E=E_,C=C_,before=(-3,-2,-1),after=(0,1,2)):
    return pd.concat([windows(M,E,before,after).assign(grp='changed'),windows(M,C,before,after).assign(grp='comparison')],ignore_index=True)
W=both(M)
con=sqlite3.connect('raw/project.db')
S=pd.read_sql('select * from product_window',con)
x=W.merge(S,on=['stock','mi','grp'],how='outer',suffixes=('','_s'),indicator=True)
cols=[c+s for c in('orders','units','revenue') for s in('_before','_after')]
dif=max((x[c]-x[c+'_s']).abs().max() for c in cols)
pc=pd.read_sql('select stock,mi,old_price,new_price from price_change',con).merge(E_,on=['stock','mi'],how='outer')
R['check']=dict(sales_pandas=len(k),sales_sql=con.execute('select count(*) from sales').fetchone()[0],rows=len(x),unmatched=int((x._merge!='both').sum()),max_diff=float(dif),price_mismatch=int(((pc.old-pc.old_price).abs()+(pc.new-pc.new_price).abs()>1e-9).sum()))
print(R['check']); assert R['check']['unmatched']==0 and dif<.01
# ---------- measure
def lr(W,c): return np.log(W[c+'_after']/W[c+'_before'])
def rel(W,c='orders',boot=B,cluster=None):
    W=W[(W[c+'_before']>0)&(W[c+'_after']>0)]; v=lr(W,c)
    ch=W.grp=='changed'; T=[];n=[];BB=[]
    for m in sorted(W[ch].mi.unique()):
        t=v[ch&(W.mi==m)]; q=v[~ch&(W.mi==m)].to_numpy()
        T.append(t.mean()-q.mean()); n.append(len(t))
        if boot:
            qb=q[rng.integers(0,len(q),(boot,len(q)))].mean(1)
            if cluster is None: tt=t.to_numpy(); s=tt[rng.integers(0,len(tt),(boot,len(tt)))]; BB.append((s.sum(1)-len(tt)*qb,np.full(boot,len(tt))))
            else:
                gr=t.groupby(W.loc[t.index].apply(lambda r:cluster[(r.stock,r.mi)],axis=1)).agg(['sum','size']); i=rng.integers(0,len(gr),(boot,len(gr)))
                ss,nn=gr['sum'].to_numpy()[i].sum(1),gr['size'].to_numpy()[i].sum(1); BB.append((ss-nn*qb,nn))
    est=np.exp(np.average(T,weights=n)); 
    if not boot: return est
    z=np.exp(sum(s for s,_ in BB)/sum(c for _,c in BB)); lo,hi=np.percentile(z,[2.5,97.5])
    return dict(est=est,lo=lo,hi=hi,n=int(sum(n)),ncomp=int((~ch&W.mi.isin(W[ch].mi)).sum()))
def word(lo,hi): return 'fell' if hi<1 else 'held' if lo>.9 else 'cannot tell'
R['main']={c:rel(W,c) for c in('orders','units','revenue')}
waves=[m for m,n in E_.mi.value_counts().sort_index().items() if n>1]
R['wave']={lab(m):{c:rel(W[W.mi==m],c) for c in('orders','units','revenue')} for m in sorted(E_.mi.unique()) if m in waves}
raw={}
for g in('changed','comparison'):
    for m in waves: raw[f'{lab(m)} {g}']=float(np.exp(lr(W[(W.mi==m)&(W.grp==g)],'orders').mean()))
R['raw_orders_ratio']=raw
# price lines: products moved in the same month from the same old to the same new price
cl={(r.stock,r.mi):f'{r.mi}|{r.old}|{r.new}' for r in E_.itertuples()}
R['price_lines']=len(set(cl.values())); R['price_rise_median']=float((E_.new/E_.old-1).median())
R['price_rise_range']=[float((E_.new/E_.old-1).min()),float((E_.new/E_.old-1).max())]
# ---------- attempts to disprove
D={}
D['Main result']=R['main']['orders']
D['Price lines drawn as blocks']=rel(W,cluster=cl)
D['2 months before and after']=rel(both(M,before=(-2,-1),after=(0,1)))
D['Month of the change left out']=rel(both(M,before=(-3,-2),after=(1,2)))
top=k.groupby('cust').rev.sum().sort_values(ascending=False); R['top20_share']=float(top.head(20).sum()/top.sum())
D['Without the 20 largest customers']=rel(both(months(k[~k.cust.isin(top.index[:20])])))
# possible stock-out: more than 14 days in a row without an order inside the six months
days={s:np.sort(g.unique()) for s,g in k.assign(dd=(k.ts-pd.Timestamp('2009-12-01')).dt.days).groupby('stock').dd}
def gap(s,m):
    f=lambda m:(pd.Timestamp((m-1)//12,(m-1)%12+1,1)-pd.Timestamp('2009-12-01')).days
    lo,hi=f(m-3),f(m+3); q=days[s]; q=q[(q>=lo)&(q<hi)]; return np.diff(np.r_[lo-1,q,hi]).max()-1
W['gap']=[gap(s,m) for s,m in zip(W.stock,W.mi)]
D['Without possible stock-outs']=rel(W[W.gap<=14]); R['stockout_dropped']=W[W.gap>14].grp.value_counts().to_dict()
# similar size: comparison products within the range of orders before the change of that wave's changed products
keep=[]
for m,g in W.groupby('mi'):
    c=g[g.grp=='changed'].orders_before; keep.append(g[(g.grp=='changed')|g.orders_before.between(c.quantile(.1),c.quantile(.9))])
D['Comparison products of similar size']=rel(pd.concat(keep))
# without the after-change minimum of 10 orders
F=M.p.unstack(); O=M.orders.unstack(fill_value=0); e2,c2=[],[]
for m in sorted(E_.mi.unique()):
    q=F[list(range(m-3,m+3))]; ok=(O[[m-3,m-2,m-1]]>=10).all(axis=1); q=q[ok]; o=q[m-1]
    st=((q[[m-2,m-3]].div(o,axis=0)-1).abs()<.01).all(axis=1); r=q[[m,m+1,m+2]].div(o,axis=0)
    new=q[[m,m+1,m+2]].bfill(axis=1)[m]; same=((q[[m,m+1,m+2]].div(new,axis=0)-1).abs()<.01)|q[[m,m+1,m+2]].isna()
    z=st&same.all(axis=1)&new.notna()
    e2+=[(s,m) for s in q.index[z&((new/o-1).abs()>=.05)]]; c2+=[(s,m) for s in q.index[z&((new/o-1).abs()<.01)]]
E2=pd.DataFrame(e2,columns=['stock','mi']);C2=pd.DataFrame(c2,columns=['stock','mi'])
W2=both(M,E2,C2); D['Without the 10-order minimum after the change']=rel(W2)
R['relaxed']=dict(changed=len(E2),added=len(E2.merge(E_,how='left',on=['stock','mi'],indicator=True).query("_merge=='left_only'")),comparison=len(C2),down=int(sum(F.loc[s,[m,m+1,m+2]].bfill().iloc[0]<F.at[s,m-1] for s,m in e2)))
up=[F.loc[s,[m,m+1,m+2]].bfill().iloc[0]>F.at[s,m-1] for s,m in e2]
D['Same, price increases only']=rel(both(M,E2[up],C2)); R['relaxed']['up']=int(sum(up))
# earlier drift: same products, months -6..-4 against -3..-1, before any price change (placebo in time)
W3=both(M,before=(-6,-5,-4),after=(-3,-2,-1)); W3=W3[(W3.mi-6>=M.index.get_level_values('mi').min())&(W3.orders_before>=10)]
D['Fake date: 3 months before the real change']=rel(W3)
R['checks']=D
# placebo in products: call as many random unchanged products "changed", 5,000 times
v=lr(W,'orders'); T=np.zeros(5000); N=0
for m,g in W.groupby('mi'):
    n=(g.grp=='changed').sum(); q=v[g.index[g.grp=='comparison']].to_numpy(); N+=n
    for i in range(5000):
        p=rng.permutation(len(q)); T[i]+=n*(q[p[:n]].mean()-q[p[n:]].mean())
pl=np.exp(T/N); R['placebo']=dict(lo=np.percentile(pl,2.5),hi=np.percentile(pl,97.5),median=np.median(pl),share_as_extreme=float((np.abs(np.log(pl))>=abs(np.log(R['main']['orders']['est']))).mean()))
R['leave_one_wave_out']={lab(m):rel(W[W.mi!=m]) for m in waves}
# ---------- products
nm=k.groupby('stock').descr.agg(lambda s:' '.join(s.mode().iloc[0].split()))
A=W[W.grp=='changed'].merge(E_,on=['stock','mi']); 
q={m:v[(W.mi==m)&(W.grp=='comparison')] for m in A.mi.unique()}
A['rel']=[np.exp(np.log(r.orders_after/r.orders_before)-q[r.mi].mean()) for r in A.itertuples()]
A['lo']=[r.rel/np.exp(q[r.mi].quantile(.975)-q[r.mi].mean()) for r in A.itertuples()]
A['hi']=[r.rel/np.exp(q[r.mi].quantile(.025)-q[r.mi].mean()) for r in A.itertuples()]
A['verdict']=[word(l,h) for l,h in zip(A.lo,A.hi)]
A['month']=A.mi.map(lab); A['name']=A.stock.map(nm); W['month']=W.mi.map(lab); W['name']=W.stock.map(nm)
A=A.sort_values(['orders_before','stock'],ascending=[False,True]); A['detail']=(A.groupby('mi').cumcount()<3)
A.loc[A[A.detail].index[10:],'detail']=False
R['verdicts_all']=A.verdict.value_counts().to_dict()
A.to_csv('out/changed.csv',index=False); W.to_csv('out/windows.csv',index=False)
json.dump(R,open('out/results.json','w'),indent=1,default=float)
f=lambda r:f"{r['est']:.3f} [{r['lo']:.3f},{r['hi']:.3f}] n={r['n']}/{r['ncomp']} {word(r['lo'],r['hi'])}"
for t in('main','checks','leave_one_wave_out'):
    print('--',t); [print(f'{n:48}',f(r)) for n,r in R[t].items()]
for m,w in R['wave'].items(): [print(m,c,f(r)) for c,r in w.items()]
print({a:b for a,b in R.items() if a not in('main','checks','wave','leave_one_wave_out')})
print(A[A.detail][['stock','name','month','old','new','orders_before','orders_after','rel','lo','hi','verdict','gap']].round(2).to_string())
