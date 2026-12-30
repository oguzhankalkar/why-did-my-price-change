"""Monthly sales of the 12 doormats whose list price rose in Sep 2010. Uses the cleaned sales table from project.sql."""
import sqlite3,pandas as pd,json
c=sqlite3.connect('raw/project.db')
s=pd.read_sql("select s.* from sales s join price_change p on p.stock=s.stock and p.month='2010-09' where s.stock in (select stock from sales where descr like '%DOORMAT%')",c)
s['m']=s.ts.str[:7]; assert s.stock.nunique()==12
ja=s[s.m.isin(['2010-07','2010-08'])]; b=ja.groupby('cust').qty.sum().idxmax(); s['big']=s.cust==b
M=s.pivot_table(index='m',columns='big',values='qty',aggfunc='sum',fill_value=0).rename(columns={True:'big',False:'others'}); O=s[~s.big].groupby('m').invoice.nunique()
M['orders_others']=O; M=M[M.index<'2011-12']; M.to_csv('out/doormats.csv'); print(M)
P={'before':['2010-06','2010-07','2010-08'],'after':['2010-09','2010-10','2010-11']}
R={k:dict(total=int(M.loc[v,['big','others']].sum().sum()),others=int(M.loc[v,'others'].sum()),orders_others=int(s[~s.big&s.m.isin(v)].invoice.nunique()),customers_others=int(s[~s.big&s.m.isin(v)].cust.nunique())) for k,v in P.items()}
B=s[s.big]; R['big']=dict(share_jul_aug=float(ja[ja.cust==b].qty.sum()/ja.qty.sum()),units_jul_aug=int(ja[ja.cust==b].qty.sum()),prices=B.groupby('price').qty.sum().to_dict(),max_price=float(B.price.max()),after_prices=sorted(B[B.m>='2010-09'].price.unique()),orders=B.groupby('m').invoice.nunique().to_dict(),after_units=int(B[B.m>='2010-09'].qty.sum()),first_after=B[B.m>='2010-09'].m.min(),min_line=int(B.qty.min()),max_line=int(B.qty.max()))
o=s[~s.big]; R['others_price_qty']=o.assign(q=pd.cut(o.qty,[0,1,9,24,99,9999])).groupby(['q','price'],observed=True).size().reset_index(name='n').query('n>40').astype(str).values.tolist()
R['max_order_others_after']=int(o[o.m.isin(P['after'])].qty.max())
json.dump(R,open('out/doormats.json','w'),indent=1); print(json.dumps(R))
W=pd.read_csv('out/windows.csv'); g=W[(W.month=='2010-09')&(W.grp=='comparison')]; print('comparison units total',g.units_before.sum(),g.units_after.sum(),'orders',g.orders_before.sum(),g.orders_after.sum())
# same yardstick for both groups: orders per product, added up over products
per=lambda v:int(o[o.m.isin(v)].groupby('stock').invoice.nunique().sum())
R['product_orders_others']=[per(P['before']),per(P['after'])]; R['product_orders_comparison']=[int(g.orders_before.sum()),int(g.orders_after.sum())]
R['list_price_by_month']=pd.read_sql("select mi,list_price,count(*) n from product_month where stock in (%s) and orders>=10 group by mi,list_price"%','.join("'%s'"%x for x in s.stock.unique()),c).assign(m=lambda x:[f'{(i-1)//12}-{(i-1)%12+1:02d}' for i in x.mi]).groupby('m').apply(lambda x:dict(zip(x.list_price.astype(str),x.n.astype(int).tolist()))).to_dict()
print(R['product_orders_others'],R['product_orders_comparison'],R['list_price_by_month'])
R['others_monthly_products']=o.groupby('m').stock.nunique().to_dict(); print(R['others_monthly_products'])
print(B[B.m.isin(['2010-07','2010-08'])].groupby(['m','invoice']).agg(u=('qty','sum'),lo=('price','min'),hi=('price','max')))
json.dump(R,open('out/doormats.json','w'),indent=1)
