"""One-page note, second version. Every number is read from out/*.json and out/doormats.csv."""
import json,pandas as pd
from playwright.sync_api import sync_playwright
D=json.load(open('out/doormats.json'));R=json.load(open('out/results.json'));M=pd.read_csv('out/doormats.csv')
b,a,big=D['before'],D['after'],D['big']; n=lambda x:f'{x:,}'; pct=lambda t:f'{t[1]/t[0]-1:.0%}'
assert a['total']==a['others'] and big['first_after']=='2011-05' and big['after_prices']==[4.58] and sum(big['orders'][m] for m in('2010-07','2010-08'))==3
blk=R['checks']['Price lines drawn as blocks']; OR,GR='#d9541e','#aeb4ba'
# chart: 24 months, stacked columns
W,H,X0,Y0=680,262,34,222; sc=170/6000; st=(W-X0-4)/24; bw=17
y=lambda v:Y0-v*sc
s=f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Doormats sold per month, one large customer against everyone else">'
for t in(0,2000,4000,6000): s+=f'<line x1="{X0}" x2="{W}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{"#222" if t==0 else "#e4e4e4"}" stroke-width="1"/><text x="{X0-6}" y="{y(t)+4:.1f}" text-anchor="end" class="ax">{t:,}</text>'
xs={}
for i,r in M.iterrows():
    x=X0+i*st+(st-bw)/2; xs[r.m]=x; top=y(r.others); s+=f'<rect x="{x:.1f}" y="{top:.1f}" width="{bw}" height="{Y0-top:.1f}" fill="{GR}"/>'
    if r.big: s+=f'<rect x="{x:.1f}" y="{y(r.others+r.big):.1f}" width="{bw}" height="{r.big*sc-1.5:.1f}" fill="{OR}"/>'
    s+=f'<text x="{x+bw/2:.1f}" y="{Y0+15}" text-anchor="middle" class="ax">{"DJFMAMJJASON"[i%12]}</text>'
for m0,m1,l in(('2010-01','2010-11','2010'),('2011-01','2011-11','2011')):
    s+=f'<text x="{(xs[m0]+xs[m1]+bw)/2:.1f}" y="{Y0+32}" text-anchor="middle" class="yr">{l}</text>'
xp=xs['2010-09']-(st-bw)/2
s+=f'<line x1="{xp:.1f}" x2="{xp:.1f}" y1="22" y2="{Y0}" stroke="#222" stroke-width="1.2" stroke-dasharray="4 3"/><text x="{xp+7:.1f}" y="31" class="nb">List price goes up,</text><text x="{xp+7:.1f}" y="46" class="n">£7.49 to £7.95</text>'
xa=xs['2010-07']-8; s+=f'<text x="{xa:.1f}" y="62" text-anchor="end" class="nb">One customer buys {n(big["units_jul_aug"])}</text><text x="{xa:.1f}" y="77" text-anchor="end" class="n">in two months</text>'
xb=xs['2011-05']-8; s+=f'<text x="{xb:.1f}" y="92" text-anchor="end" class="nb">Same customer is back,</text><text x="{xb:.1f}" y="107" text-anchor="end" class="n">still paying £4.58</text></svg>'
key=f'<p class="key"><i style="background:{OR}"></i>one large customer <i style="background:{GR};margin-left:14pt"></i>everyone else</p>'
h=f'''<h1>Doormat sales halved after a price rise.<br>The whole drop was one customer.</h1>
<p>In September 2010 a UK online gift shop raised the list price of 12 doormats from £7.49 to £7.95. Over the next three months it sold {n(a['total'])} of them. In the three months before, it had sold {n(b['total'])}. If those were your doormats, you would probably want the old price back.</p>
<p>Then we split the sales by customer.</p>
<div class="fig"><p class="ft">Doormats sold per month</p>{key}{s}</div>
<table><tr><th></th><th>Jun to Aug 2010<br><span>before</span></th><th>Sep to Nov 2010<br><span>after</span></th></tr>
<tr><td>The large customer</td><td>{n(big['units_jul_aug'])}</td><td>0</td></tr><tr><td>Everyone else</td><td>{n(b['others'])}</td><td>{n(a['others'])}</td></tr><tr class="t"><td>All doormats</td><td>{n(b['total'])}</td><td>{n(a['total'])}</td></tr></table>
<h2>Did the new price scare that customer off?</h2>
<p>It doesn't look like it. They never paid the list price. Most of their doormats cost them £4.58 each, and that is what they paid again when they came back in May 2011. They seem to buy a lot, stop for a few months, and buy a lot again.</p>
<h2>So the price rise was harmless?</h2>
<p>We can't say that either. Everyone else bought as many doormats as before, but autumn is when this shop got busier. Orders for products with an unchanged price grew {pct(D['product_orders_comparison'])}. Doormat orders from everyone else grew {pct(D['product_orders_others'])}. The price could be the reason. So could empty shelves, or people buying other things before Christmas. The data has no stock levels or promotions, so it can't tell us which.</p>
<h2>What I would do</h2>
<p>Ask the large customer when they plan to order next. Keep them on a separate line in the sales report. And check whether the doormats were in stock that autumn before touching the price.</p>
<div class="foot"><p>The doormats were the clearest case, and we picked them after seeing the results. Across all {R['main']['orders']['n']} price rises we found in this shop, orders ended up about {abs(blk['est']-1):.0%} behind products with an unchanged price. The real figure is most likely somewhere from {abs(blk['lo']-1):.0%} behind to {blk['hi']-1:.0%} ahead, so that one stays open.</p>
<p>Data: Online Retail II by D. Chen, UCI Machine Learning Repository, CC BY 4.0. UK orders with a customer number. Project by Oguzhan Kalkar. Claude, an AI assistant, did the analysis and wrote this note. Nobody outside the project has checked it.</p></div>'''
assert '\u2014' not in h and '\u2013' not in h
css='''@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;padding:15mm 21mm 0;font:11pt/1.42 "Bitstream Charter",Gelasio,Georgia,serif;color:#1c1c1c}
h1{font-size:20.5pt;line-height:1.18;margin:0 0 9pt;font-weight:700}h2{font-size:11.5pt;margin:9pt 0 1pt}p{margin:0 0 5pt}
.fig{margin:8pt 0 4pt}.ft{font:600 9.5pt "Inter Display",Arial,sans-serif;margin:0}.key{font:9pt "Inter Display",Arial,sans-serif;color:#444;margin:2pt 0 0}.key i{display:inline-block;width:8pt;height:8pt;margin-right:4pt}
svg{width:100%;display:block}svg text{font-family:"Inter Display",Arial,sans-serif}.ax{font-size:10.5px;fill:#666}.yr{font-size:11px;fill:#333}.n{font-size:12px;fill:#222}.n,.nb{paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round}.nb{font-size:12px;font-weight:600;fill:#222}
table{border-collapse:collapse;width:100%;font:9.8pt "Inter Display",Arial,sans-serif;font-variant-numeric:tabular-nums;margin:2pt 0 4pt}td,th{padding:3pt 0;border-bottom:1px solid #ddd;text-align:right;font-weight:400}th{line-height:1.2;vertical-align:bottom}th span{color:#777}td:first-child{text-align:left}.t td{font-weight:600;border-bottom:0;border-top:1px solid #222}
.foot{margin-top:10pt;font-size:8.8pt;line-height:1.36;color:#555}.foot p{margin:0 0 3pt}'''
with sync_playwright() as pw:
    g=pw.chromium.launch().new_page(); g.set_content(f'<!doctype html><html lang=en><title>Doormat sales halved after a price rise</title><style>{css}</style><body>{h}'); g.pdf(path='out/brand_note.pdf',prefer_css_page_size=True,print_background=True)
    # the chart alone, for the README, and a version with a headline for a post
    base=css.split("}",1)[1]; card=lambda w,pad,x:f'<!doctype html><style>{base} body{{width:{w}px;padding:{pad}px;background:#fff}}</style><body>{x}'
    b2=pw.chromium.launch(); q=b2.new_page(viewport=dict(width=860,height=400),device_scale_factor=2)
    q.set_content(card(860,28,f'<p class="ft" style="font-size:16px">Doormats sold per month</p>{key}{s}')); q.screenshot(path='images/doormats.png',full_page=True)
    q=b2.new_page(viewport=dict(width=1080,height=400),device_scale_factor=2)
    sq=f'''<h1 style="font-size:54px;margin:0 0 34px">Doormat sales halved after a price rise. The whole drop was one customer.</h1><p class="ft" style="font-size:24px;margin:46px 0 6px">Doormats sold per month</p><div style="zoom:1.75">{key}</div><div style="margin-top:26px">{s}</div><p style="font:22px/1.45 'Inter Display',Arial;color:#444;margin-top:48px">Three months before and after the rise: everyone else bought {n(b['others'])} and then {n(a['others'])}. The large customer bought {n(big['units_jul_aug'])} and then none.</p><p style="font:17px 'Inter Display',Arial;color:#777;margin-top:16px">Data: Online Retail II, D. Chen, UCI, CC BY 4.0. UK orders with a customer number.</p>'''
    q.set_content(card(1080,70,sq)); q.screenshot(path='images/post_image.png',full_page=True)
