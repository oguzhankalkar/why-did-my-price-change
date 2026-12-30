import pandas as pd,numpy as np
d=pd.read_pickle('raw/all.pkl');n0=len(d);print('raw',n0)
ov=(d.sheet=='Year 2010-2011')&(d.ts<=d[d.sheet=='Year 2009-2010'].ts.max())
print('overlap rows in sheet2',ov.sum(),'in sheet1',((d.sheet=='Year 2009-2010')&(d.ts>='2010-12-01')).sum())
inv1=set(d[d.sheet=='Year 2009-2010'].invoice);print('overlap rows whose invoice also in sheet1',d[ov].invoice.isin(inv1).sum())
d=d[~(ov&d.invoice.isin(inv1))];print('after overlap',len(d))
print('exact dup',d.drop(columns='sheet').duplicated().sum())
c=d.invoice.str.startswith('C');print('cancel',c.sum(),'other prefix',d[~d.invoice.str[0].str.isdigit()&~c].shape[0])
prod=d.stock.str.match(r'^\d{5}[A-Za-z]{0,2}$');print('nonproduct rows',(~prod).sum(),d[~prod].stock.value_counts().head(12).to_dict())
print('price<=0',(d.price<=0).sum(),'qty<=0 noncancel',((d.qty<=0)&~c).sum())
s=d[~c&prod&(d.price>0)&(d.qty>0)&d.invoice.str[0].str.isdigit()].copy();print('clean sales',len(s),'products',s.stock.nunique())
s['nocust']=s.cust.isna();print('nocust share',s.nocust.mean())
# same product: price with / without customer id
g=s.groupby(['stock','nocust']).price.median().unstack().dropna();print('median ratio nocust/cust',(g[True]/g[False]).describe().round(2).to_dict())
k=s[~s.nocust&(s.country=='United Kingdom')].copy();print('UK w/ cust',len(k),k.stock.nunique())
# bulk effect: within product-month, does price fall with quantity
k['m']=k.ts.dt.to_period('M')
t=k.groupby(['stock','m']).filter(lambda x:len(x)>=20)
def f(x):
    q=x.qty.rank(pct=True);lo=x[q<=.5].price.median();hi=x[x.qty>=x.qty.quantile(.9)].price.median();return hi/lo
r=t.groupby(['stock','m'])[['qty','price']].apply(f);print('product-months',len(r),'top-decile qty price below typical',(r<.98).mean().round(3),r.median())
# list price per month = modal price
mode=k.groupby(['stock','m']).price.agg(lambda x:x.mode().iloc[0]).rename('p');cnt=k.groupby(['stock','m']).agg(n=('invoice','nunique'),units=('qty','sum'),share=('price',lambda x:(x==x.mode().iloc[0]).mean()))
M=cnt.join(mode).reset_index();M['ok']=(M.n>=10)
ok=M[M.ok].sort_values(['stock','m']);ok['prev']=ok.groupby('stock').p.shift();ok['mi']=ok.m.dt.year*12+ok.m.dt.month;ok['gap']=ok.groupby('stock').mi.diff()
ch=ok[(ok.gap==1)&((ok.p/ok.prev-1).abs()>=.05)]
print('modal share median',ok.share.median(),'products with>=10 orders/mo ever',ok.stock.nunique())
print('list price changes >=5%',len(ch),'products',ch.stock.nunique(),'up',(ch.p>ch.prev).sum(),'down',(ch.p<ch.prev).sum())
# stable: 3 months at old, 3 months at new
w=ok.set_index(['stock','m']);ev=[]
for i,x in ch.iterrows():
    try: a=[w.loc[(x.stock,x.m-j)] for j in (1,2,3)];b=[w.loc[(x.stock,x.m+j)] for j in (0,1,2)]
    except KeyError: continue
    if all(abs(y.p/a[0].p-1)<.01 for y in a) and all(abs(y.p/b[0].p-1)<.01 for y in b): ev.append((x.stock,str(x.m),a[0].p,x.p))
e=pd.DataFrame(ev,columns=['stock','m','old','new']);print('stable 3+3 events',len(e),e.stock.nunique(),'up',(e.new>e.old).sum());
e['descr']=e.stock.map(k.groupby('stock').descr.agg(lambda x:x.mode().iloc[0]));print(e.head(80).to_string())
print(e.m.value_counts().sort_index().to_dict())
k['wh']=k.groupby('invoice').qty.transform('sum');print('order qty median',k.groupby('invoice').qty.sum().median())
