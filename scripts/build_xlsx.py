import pandas as pd, json
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter as L
R=json.load(open('out/results.json')); A=pd.read_csv('out/changed.csv',dtype={'stock':str}); W=pd.read_csv('out/windows.csv',dtype={'stock':str})
A=A.sort_values(['mi','stock']).reset_index(drop=True); C=W[W.grp=='comparison'].sort_values(['mi','stock']).reset_index(drop=True)
wb=Workbook(); F='Arial'
H=PatternFill('solid',fgColor='1F3A5F'); INP=PatternFill('solid',fgColor='FFFF00'); G=PatternFill('solid',fgColor='EEF2F7')
def put(ws,r,c,v,fmt=None,bold=False,color='000000',fill=None,wrap=False,size=10):
    x=ws.cell(r,c,v); x.font=Font(name=F,size=size,bold=bold,color=color)
    if fmt:x.number_format=fmt
    if fill:x.fill=fill
    x.alignment=Alignment(wrap_text=wrap,vertical='top' if wrap else 'center',horizontal='center' if isinstance(v,str) and (v.startswith('=IF(1+') or v=='yes') else None); return x
def head(ws,r,hs):
    for i,h in enumerate(hs,1): put(ws,r,i,h,bold=True,color='FFFFFF',fill=H,wrap=True)
    ws.row_dimensions[r].height=44
def widths(ws,w):
    for i,x in enumerate(w,1): ws.column_dimensions[L(i)].width=x
IN,LK='0000FF','008000'; PCT='+0.0%;-0.0%;0.0%'; 
rd=wb.active; rd.title='Read me'; pl=wb.create_sheet('Product list'); ba=wb.create_sheet('Before and after'); de=wb.create_sheet('Detail products'); ck=wb.create_sheet('Checks'); cd=wb.create_sheet('Comparison data')
# product list
put(pl,1,1,'Products whose price went up and stayed up',bold=True,size=14); put(pl,2,1,'Prices in GBP. A price step is one move from the same old price to the same new price in the same month. Product 15036 is listed twice because its price rose twice.')
head(pl,4,['Product code','Product','Month of the change','Old price','New price','Price rise','Price step','Detail product'])
steps={}
for i,r in A.iterrows():
    n=i+5; st=steps.setdefault((r.mi,r.old,r.new),len(steps)+1)
    for c,v in enumerate([r.stock,r['name'],r.month],1): put(pl,n,c,v,color=IN)
    put(pl,n,4,r.old,'0.00',color=IN);put(pl,n,5,r.new,'0.00',color=IN);put(pl,n,6,f'=E{n}/D{n}-1','0.0%');put(pl,n,7,st,color=IN);put(pl,n,8,'yes' if r.detail else '',color=IN)
e=4+len(A); widths(pl,[14,46,14,11,11,11,11,11]); pl.freeze_panes='A5'; pl.auto_filter.ref=f'A4:H{e}'
# comparison data
put(cd,1,1,'Products whose price stayed within 1% over the same six months',bold=True,size=14); put(cd,2,1,'Before = 3 months before the month of the change. After = the month of the change and the 2 months after it. Revenue in GBP. Sorted by month; keep the order, the ranges on other sheets use it.')
hs=['Product code','Product','Month of the change','Orders before','Orders after','Units before','Units after','Revenue before','Revenue after','Log change orders','Log change units','Log change revenue']; head(cd,4,hs)
def rows(ws,df,r0):
    for i,r in df.iterrows():
        n=r0+i
        for c,v in enumerate([r.stock,r['name'],r.month],1): put(ws,n,c,v,color=IN)
        for c,k in enumerate(['orders_before','orders_after','units_before','units_after','revenue_before','revenue_after'],4): put(ws,n,c,round(float(r[k]),2),'#,##0',color=IN)
        for c,(a,b) in enumerate([('D','E'),('F','G'),('H','I')],10): put(ws,n,c,f'=LN({b}{n}/{a}{n})','0.000')
rows(cd,C,5); ce=4+len(C); widths(cd,[14,40,14]+[12]*9); cd.freeze_panes='A5'
# before and after
put(ba,1,1,'Sales after the price rise, compared with products whose price stayed the same',bold=True,size=14)
put(ba,2,1,'Blue = values from the scripts. Black = live formulas. Ranges cannot be calculated with a simple formula, so they are pasted from the bootstrap in analysis.py (10,000 draws).')
put(ba,3,1,'Limit for "fell"');put(ba,3,2,1.0,'0.00',color=IN,fill=INP);put(ba,3,3,'whole range below this');put(ba,4,1,'Limit for "held"');put(ba,4,2,.9,'0.00',color=IN,fill=INP);put(ba,4,3,'whole range above this')
head(ba,6,['Group','Price rises','Comparison products','Orders, relative change','Range from','Range to','Result for orders','Units, relative change','Range from','Range to','Revenue, relative change','Range from','Range to','Orders, changed products','Orders, comparison products'])
P0=16; s,t=P0+1,P0+len(A); ms=list(R['wave'])
for i,m in enumerate(['All']+ms):
    n=7+i; q=R['main'] if m=='All' else R['wave'][m]; put(ba,n,1,'All 72 rises' if m=='All' else m,bold=m=='All')
    put(ba,n,2,f'=COUNTA(C{s}:C{t})' if m=='All' else f'=COUNTIF(C{s}:C{t},A{n})'); put(ba,n,3,f"=COUNTA('Comparison data'!C5:C{ce})" if m=='All' else f"=COUNTIF('Comparison data'!C5:C{ce},A{n})",color=LK)
    for k,c,col in(('orders',4,'M'),('units',8,'N'),('revenue',11,'O')):
        put(ba,n,c,f'=EXP(AVERAGE({col}{s}:{col}{t}))-1' if m=='All' else f'=EXP(AVERAGEIFS({col}{s}:{col}{t},C{s}:C{t},A{n}))-1',PCT,bold=True)
        put(ba,n,c+1 ,round(q[k]['lo']-1,4),PCT,color=IN);put(ba,n,c+2,round(q[k]['hi']-1,4),PCT,color=IN)
    put(ba,n,7,f'=IF(1+F{n}<$B$3,"fell",IF(1+E{n}>$B$4,"held","cannot tell"))',bold=True)
    if m!='All': put(ba,n,14,f'=EXP(AVERAGEIFS(J{s}:J{t},C{s}:C{t},A{n}))-1',PCT);put(ba,n,15,f"=EXP(AVERAGEIFS('Comparison data'!J5:J{ce},'Comparison data'!C5:C{ce},A{n}))-1",PCT,color=LK)
put(ba,13,1,'Two rises (Mar 2010 and Aug 2010) stand alone. They count in the total but have no row of their own.')
put(ba,14,1,'Relative change: -10% means orders grew 10% less, or fell 10% more, than for products whose price stayed the same. "Held" is not proof of no effect.')
head(ba,P0,hs+['Relative orders (log)','Relative units (log)','Relative revenue (log)','Orders, relative change'])
rows(ba,A,s)
for n in range(s,t+1):
    for a,b in(('M','J'),('N','K'),('O','L')): put(ba,n,ord(a)-64,f"={b}{n}-AVERAGEIFS('Comparison data'!{b}$5:{b}${ce},'Comparison data'!$C$5:$C${ce},$C{n})",'0.000',color=LK)
    put(ba,n,16,f'=EXP(M{n})-1',PCT)
widths(ba,[17,46,14]+[12]*13); ba.row_dimensions[6].height=58
# details
put(de,1,1,'Ten best sellers before the change, at most three per wave',bold=True,size=14)
put(de,2,1,'The range shows how far products move without any price change: the middle 95% of the comparison products in the same months.')
head(de,4,['Product code','Product','Month of the change','Old price','New price','Orders before','Orders after','Plain change in orders','Comparison products, same months','Relative change','Range from','Range to','Result'])
D=A[A.detail].sort_values(['mi','orders_before'],ascending=[True,False])
for i,(j,r) in enumerate(D.iterrows()):
    n=5+i; b=s+j; p=5+j
    put(de,n,1,f"='Product list'!A{p}",color=LK);put(de,n,2,f"='Product list'!B{p}",color=LK);put(de,n,3,f"='Product list'!C{p}",color=LK)
    put(de,n,4,f"='Product list'!D{p}",'0.00',color=LK);put(de,n,5,f"='Product list'!E{p}",'0.00',color=LK)
    put(de,n,6,f"='Before and after'!D{b}",'#,##0',color=LK);put(de,n,7,f"='Before and after'!E{b}",'#,##0',color=LK)
    put(de,n,8,f'=G{n}/F{n}-1',PCT); rg="'Comparison data'!$C$5:$C$%d"%ce
    put(de,n,9,f"=EXP(AVERAGEIFS('Comparison data'!$J$5:$J${ce},{rg},C{n}))-1",PCT,color=LK); put(de,n,10,f'=(1+H{n})/(1+I{n})-1',PCT,bold=True)
    blk=f"INDEX('Comparison data'!$J$5:$J${ce},MATCH(C{n},{rg},0)):INDEX('Comparison data'!$J$5:$J${ce},MATCH(C{n},{rg},0)+COUNTIF({rg},C{n})-1)"
    put(de,n,11,f'=(1+H{n})/EXP(PERCENTILE({blk},0.975))-1',PCT,color=LK);put(de,n,12,f'=(1+H{n})/EXP(PERCENTILE({blk},0.025))-1',PCT,color=LK)
    put(de,n,13,f"=IF(1+L{n}<'Before and after'!$B$3,\"fell\",IF(1+K{n}>'Before and after'!$B$4,\"held\",\"cannot tell\"))",bold=True)
v=R['verdicts_all']; put(de,16,1,f"All ten are \"cannot tell\". Of all 72 rises, {v['cannot tell']} are \"cannot tell\", {v.get('held',0)} \"held\" and {v.get('fell',0)} \"fell\". One product alone says very little, even a best seller.")
widths(de,[14,38,14]+[12]*10); de.freeze_panes='C5'
# checks
put(ck,1,1,'Attempts to disprove the result',bold=True,size=14); put(ck,2,1,'Values from analysis.py and added_later.py. Limits for the words are on the sheet Before and after.')
hh=['Check','Relative change','Range from','Range to','Result','Changed products','Comparison products']
def block(r,title,items):
    put(ck,r,1,title,bold=True,size=11); head(ck,r+1,hh); r+=2
    for k,q in items:
        put(ck,r,1,k.replace('rice lines','rice steps')); 
        for c,x in((2,q['est']-1),(3,q['lo']-1),(4,q['hi']-1)): put(ck,r,c,round(x,4),PCT,color=IN)
        put(ck,r,5,f"=IF(1+D{r}<'Before and after'!$B$3,\"fell\",IF(1+C{r}>'Before and after'!$B$4,\"held\",\"cannot tell\"))",bold=True);put(ck,r,6,q['n'],color=IN);put(ck,r,7,q['ncomp'],'#,##0',color=IN); r+=1
    return r+1
late='Same, price increases only'; ch=R['checks']
r=block(4,'Orders. Chosen before looking at the results',[(k,q) for k,q in ch.items() if k!=late]+[(f'Without the {k} wave',q) for k,q in R['leave_one_wave_out'].items()])
p=R['placebo']; put(ck,r-1,1,f"Placebo: {5000:,} times, random products with an unchanged price were treated as if their price had changed. 95% of these fake results lie between {p['lo']-1:+.0%} and {p['hi']-1:+.0%}. {p['share_as_extreme']:.0%} are at least as far from zero as the real result."); r+=1
Lt=R['added_later']; r=block(r,'Added later, after seeing the results',[('Without the 10-order minimum, price increases only',ch[late])]+[(k[0].upper()+k[1:],q) for k,q in Lt.items()])
put(ck,r,1,f"The check \"Without the 10-order minimum\" took in {R['relaxed']['added']} more products. {R['relaxed']['down']} of them had a lower price afterwards, so a version with increases only was added.")
widths(ck,[62,12,12,12,14,12,14])
# read me
put(rd,1,1,'Why did my price change?',bold=True,size=16); m=R['main']
f=lambda q:f"{q['est']-1:+.0%} (range {q['lo']-1:+.0%} to {q['hi']-1:+.0%})"
T=[('Question','An online shop raised the price of 71 products and kept the new price. Did those products sell less than products whose price stayed the same?'),
('Short answer',f"Orders: {f(m['orders'])}. By the rule set in advance this is \"held\", but narrowly. Units: {f(m['units'])}. Units depend heavily on a few large customers."),
('Weak point',f"The 72 rises come from {R['price_lines']} price steps in a few waves. If price steps are drawn as blocks, orders are {f(ch['Price lines drawn as blocks'])}, which is \"cannot tell\"."),
('Sheets','Product list: the 72 rises. Before and after: the result, with live formulas. Detail products: ten best sellers. Checks: attempts to disprove the result. Comparison data: the products behind the comparison.'),
('Colours','Blue = value from a script. Black = formula. Green = formula that reads another sheet. Yellow = a limit you can change.'),
('Data','Online Retail II, Chen, D., UCI Machine Learning Repository, CC BY 4.0. https://archive.ics.uci.edu/dataset/502/online+retail+ii. UK online gift shop, 1 Dec 2009 to 9 Dec 2011.'),
('Rule 1','Sales = UK, customer ID present, no cancellations, no postage, fees or manual rows, price and quantity above zero. Exact duplicate rows are counted once.'),
('Rule 2','List price of a month = the most common price among that month\'s order lines. A month needs at least 10 orders.'),
('Rule 3','Lasting change = list price moves by 5% or more, stable for 3 months before and 3 months after.'),
('Rule 4','Comparison group = products that kept their list price (within 1%) over the same 6 months.'),
('Rule 5','Main measure = number of orders containing the product, 3 months after against 3 months before, relative to the comparison group.'),
('Rule 6','Detail products = the best sellers before the change, at most 3 per wave, 10 in total.'),
('Rule 7','Results are "fell" (whole range below 1.00), "held" (whole range above 0.90) or "cannot tell". The two limits were set before the results were seen.'),
('Blind spot','A product that nearly stopped selling after a rise has too few orders to be in the list, so the result may look too mild. See the sheet Checks.'),
('Not claimed','That the price caused the result. Season, stock and promotions are not in the data.'),
('Who did what','Oguzhan Kalkar approved the question and the main rules before the analysis. An AI assistant (Claude) set the limits in rule 7, wrote the code, ran the analysis and built this file. The product figures were calculated twice, in SQL and in pandas, and agree. The ranges were calculated once. Both were written by the same AI, so this is not an outside review.')]
for i,(a,b) in enumerate(T,3): put(rd,i,1,a,bold=True,wrap=True); put(rd,i,2,b,wrap=True); rd.row_dimensions[i].height=15*(1+len(b)//105)+3
widths(rd,[16,105])
for ws in wb:
    ws.sheet_view.showGridLines=False; ws.page_setup.orientation='landscape'; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=0; ws.sheet_properties.pageSetUpPr.fitToPage=True
wb.save('out/price_change_workbook.xlsx')
