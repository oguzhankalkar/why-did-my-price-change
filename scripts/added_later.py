"""Extra checks chosen AFTER seeing the results of analysis.py. Labelled as such everywhere."""
import re
src=open('scripts/analysis.py').read(); exec(compile(src,'analysis.py','exec'))
L={}
top20=both(months(k[~k.cust.isin(top.index[:20])]))
for c in('units','revenue'):
    L[c+', price lines as blocks']=rel(W,c,cluster=cl)
    L[c+', without the 20 largest customers']=rel(top20,c)
    L[c+', fake date']=rel(W3,c)
for m in waves:
    w=W[W.mi==m]
    L[lab(m)+' orders, price lines as blocks']=rel(w,cluster=cl)
    L[lab(m)+' units, price lines as blocks']=rel(w,'units',cluster=cl)
    if (W3[(W3.mi==m)].grp=='changed').any(): L[lab(m)+' orders, fake date']=rel(W3[W3.mi==m]); L[lab(m)+' units, fake date']=rel(W3[W3.mi==m],'units')
    L[lab(m)+' orders, no 10-order minimum']=rel(W2[W2.mi==m])
    L[lab(m)+' units, without top 20 customers']=rel(top20[top20.mi==m],'units')
# doormats against everything else
door=W.name.str.contains('DOORMAT')|(W.stock.isin(['48173C']))
L['orders, without the doormats']=rel(W[~((W.grp=='changed')&door)]); L['units, without the doormats']=rel(W[~((W.grp=='changed')&door)],'units')
L['Sep 2010 without doormats, orders']=rel(W[(W.mi==waves[0])&~((W.grp=='changed')&door)])
print(json.dumps({a:[round(b[x],3) for x in('est','lo','hi')]+[b['n'],b['ncomp']] for a,b in L.items()},indent=0).replace(',\n',', ').replace('[\n','['))
R['added_later']=L
R['n_doormats']=int(((W.grp=='changed')&door).sum()); R['lines_per_wave']={lab(m):len({v for (s,mm),v in cl.items() if mm==m}) for m in waves}
print(R['n_doormats'],R['lines_per_wave'])
z=E2.merge(E_,how='left',on=['stock','mi'],indicator=True).query("_merge=='left_only'")[['stock','mi']].merge(W2[W2.grp=='changed'],on=['stock','mi']); z['name']=z.stock.map(nm); z['m']=z.mi.map(lab)
z['later']=[int(O.loc[s,[c for c in O.columns if m+2<c<=m+5]].sum()) for s,m in zip(z.stock,z.mi)]
z['price']=[f'{F.at[s,m-1]}>{F.loc[s,[m,m+1,m+2]].bfill().iloc[0]}' for s,m in zip(z.stock,z.mi)]
print(z[['stock','name','m','price','orders_before','orders_after','later']].to_string()); z.to_csv('out/dropped.csv',index=False)
# doormats: orders/units and share of largest customers before
dm=k[k.stock.isin(W[(W.grp=='changed')&door].stock)]; g=dm[(dm.mi>=waves[0]-6)&(dm.mi<waves[0]+6)]
t=g.groupby('mi').agg(lines=('invoice','size'),units=('qty','sum'),mx=('qty','max'),med=('qty','median')); t['top3cust']=g.groupby('mi').apply(lambda q:q.groupby('cust').qty.sum().nlargest(3).sum()/q.qty.sum()); print(t.round(2))
# who bought the doormats in Jul and Aug 2010
big=g[g.mi.isin([waves[0]-2,waves[0]-1])].groupby('cust').agg(units=('qty','sum'),orders=('invoice','nunique')).nlargest(4,'units'); print(big.reset_index(drop=True))
j=g[g.mi.isin([waves[0]-2,waves[0]-1])]
R['doormat_top3_share_jul_aug']=float(j.groupby('cust').qty.sum().nlargest(3).sum()/j.qty.sum()); j2=g[(g.mi>=waves[0])&(g.mi<waves[0]+3)]; R['doormat_top3_share_sep_nov']=float(j2.groupby('cust').qty.sum().nlargest(3).sum()/j2.qty.sum()); R['doormat_top1_share_jul_aug']=float(j.groupby('cust').qty.sum().max()/j.qty.sum())
print({x:R[x] for x in R if x.startswith('doormat')})
print('doormat units jun-aug / sep-nov',g[(g.mi>=waves[0]-3)&(g.mi<waves[0])].qty.sum(),j2.qty.sum())
R['doormat_units']=[int(g[(g.mi>=waves[0]-3)&(g.mi<waves[0])].qty.sum()),int(j2.qty.sum())]
# same season one year later: the doormats, Sep 2011, only those whose list price then stayed the same
yr=waves[0]+12; c11=C_[C_.mi==yr]; ds=W[(W.grp=='changed')&door].stock; sel=c11[c11.stock.isin(ds)]; print('doormats stable in Sep 2011',len(sel),'of',len(ds))
if len(sel)>2:
    y=rel(both(M,E=sel,C=c11[~c11.stock.isin(ds)])); y10=rel(W[(W.mi==waves[0])&((W.grp=='comparison')|door)]); print('doormats 2011',y,'doormats 2010',y10)
    R['added_later']['Doormats only, Sep 2010, orders']=y10; R['added_later']['Same doormats, Sep 2011, no price change, orders']=y
    e10=E_[E_.stock.isin(sel.stock)&(E_.mi==waves[0])]; y=rel(both(M,E=e10,C=C_[C_.mi==waves[0]])); print('2010, only the ones stable in 2011',y); R['added_later']['Doormats only, Sep 2010, the ones compared in 2011']=y
print(R['relaxed'],R['checks']['Without the 10-order minimum after the change'],R['checks']['Same, price increases only'])
# price the largest doormat buyer paid after the rise
c0=j.groupby('cust').qty.sum().idxmax(); aft=dm[(dm.cust==c0)&(dm.mi>=waves[0])]; R['buyer_after']=dict(lo=float(aft.price.min()),hi=float(aft.price.max()),units=int(aft.qty.sum()),first=str(aft.ts.min())[:7]); print(R['buyer_after'])
json.dump(R,open('out/results.json','w'),indent=1,default=float)
# monthly orders per product, index, for the note's chart
