import json,pandas as pd
from playwright.sync_api import sync_playwright
R=json.load(open('out/results.json')); m=R['main']; w=R['wave']; ch=R['checks']; L=R['added_later']; A=pd.read_csv('out/changed.csv')
def p(x): v=round((x-1)*100); return f'{"+" if v>0 else "-" if v<0 else ""}{abs(v)}%'
def a(x): return f'{abs(round((x-1)*100))}%'
def rg(q): return f"{p(q['lo'])} to {p(q['hi'])}"
r=(A.new/A.old-1); door=A[A.name.str.contains('DOORMAT')]; dstep=door.new.iloc[0]/door.old.iloc[0]
assert len(door)==R['n_doormats']==12 and door.old.nunique()==1
by=R['buyer_after']; assert by['lo']==by['hi'] and by['first']>='2011'
blk=ch['Price lines drawn as blocks']
css='''@page{size:A4;margin:16mm 0}*{box-sizing:border-box}body{margin:0;padding:0 21mm;font:11pt/1.42 "Bitstream Charter",Gelasio,Georgia,serif;color:#1c1c1c}
h1{font-size:20.5pt;line-height:1.18;margin:0 0 8pt}h2{font-size:12pt;margin:0 0 2pt}p{margin:0 0 5pt}.q{break-inside:avoid;margin-top:12pt}
.tag{font:600 8.5pt "Inter Display",Arial,sans-serif;color:#555}.tag.ex{color:#b8430f}.foot{margin-top:14pt;font-size:8.8pt;line-height:1.36;color:#555}'''
src='Data: Online Retail II, Chen, D., UCI Machine Learning Repository, CC BY 4.0, archive.ics.uci.edu/dataset/502.'
D='<span class="tag">From the data</span>'; EX='<span class="tag ex">Example answer</span>'
q=lambda n,t,tag,b:f'<div class="q"><h2>{n}. {t}</h2><p>{tag}</p>{b}</div>'
P=lambda *x:''.join(f'<p>{i}</p>' for i in x)
jb=A[A.name.str.contains('JUMBO')&(A.month=='2011-04')&(A.old==1.95)]
d1=A[(A.stock.astype(str)=='22386')].iloc[0]
Q=[('Why did my price change?',EX,P('A price usually changes for one of three reasons: a rule you set, new sales figures, or a manual change. Ask which one applied, on what date, and what the old price was. If nobody can answer those three questions, that is the first thing to fix.','In our data the shop gave no reasons, so we cannot answer this for its products.')),
('Did the higher price hurt my sales?',D,P(f"Across all 72 rises, orders came out {a(m['orders']['est'])} lower than for products with an unchanged price. The range is {rg(m['orders'])}. That looks like \"held\", but under a stricter check the range is {rg(blk)}, so be careful with it. We also cannot say the price was the reason.")),
('Why do orders and units tell different stories?',D,P(f"Because one big buyer counts once in orders and hundreds of times in units. Orders were {a(m['orders']['est'])} behind, units {a(m['units']['est'])}. In July and August 2010 one customer bought {R['doormat_top1_share_jul_aug']:.0%} of the doormats that later went up in price. When those purchases paused, units dropped. They came back in 2011 and paid £{by['lo']:.2f}, well below the list price.")),
('My orders went up after the price rise. So the rise worked?',D,P(f"Not necessarily. In September 2010, orders for the products with a higher price typically grew {a(R['raw_orders_ratio']['2010-09 changed'])}. Products with the same price grew {a(R['raw_orders_ratio']['2010-09 comparison'])}, so most of the shop was busier that autumn. Compared with them, the first group was {a(w['2010-09']['orders']['est'])} behind.")),
('Why can you not tell me about my one product?',D,P(f"Single products jump around even when nothing changes. The pink polkadot jumbo bag had {d1.orders_before} orders before the rise and {d1.orders_after} after. Compared with unchanged products that is {p(d1.rel)}, but products without any price change often moved just as much. The range is {p(d1.lo)} to {p(d1.hi)}.",f"Of the 72 rises, {R['verdicts_all']['cannot tell']} are \"cannot tell\" when we look at them one by one.")),
('Why does my test look odd?',EX,P('Four common causes, in the order I would check them: a large order in one of the periods, a product that was out of stock, a promotion that ran in only one group, or too few orders. Look at orders per week before anything else. One strange week is easy to see there.',f"We saw the first cause in our data. Without the 20 largest customers, the gap in units shrinks from {a(m['units']['est'])} to {a(L['units, without the 20 largest customers']['est'])}.")),
('My average price went down, but I never lowered it. Why?',D,P('Probably larger orders at a lower price per piece. In 29% of the product and month pairs we checked, the largest orders paid at least 2% less than the typical order. That is why we use the most common price of the month and not the average.')),
('Why did you leave out some of my sales?',D,P('We left out cancellations, postage, fees and sales without a customer number. Sales without a customer number (22%) often had a price about twice as high for the same product. The data does not say why. Mixing them in would show price changes that never happened.')),
('How long should I wait before I judge a new price?',EX,P('Decide it before you start. We used three months before and three months after, because one month is often too thin. For a product with few orders, even three months may not be enough. Then it is better to judge a group of similar products together.')),
('What should I send you when I have a question about a price?',EX,P('The product code, the date you noticed it, the price you expected and the price you saw. Also tell us about stock-outs, promotions and unusually large orders in that period. Those three explain a lot and are often missing from sales data.'))]
faq=f'''<h1>Questions about a price change</h1>
<p>{D} means the answer uses the public sales data of a UK online gift shop, 2009 to 2011. {EX} means the answer is an example of how such a question could be handled. It does not describe a real pricing tool or company.</p><div style="height:6pt"></div>'''+''.join(q(i,*x) for i,x in enumerate(Q,1))+f'<div class="foot">{src} "Behind" always means compared with products whose price stayed the same in the same months. Project by Oguzhan Kalkar. An AI assistant (Claude) did the analysis and wrote these answers.</div>'
assert '\u2014' not in faq and '\u2013' not in faq
with sync_playwright() as pw:
    g=pw.chromium.launch().new_page(); g.set_content(f'<!doctype html><html lang=en><title>Questions a brand may ask about a price change</title><style>{css}</style><body>{faq}'); g.pdf(path='out/faq.pdf',prefer_css_page_size=True,print_background=True)
