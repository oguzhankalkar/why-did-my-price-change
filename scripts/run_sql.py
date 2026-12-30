"""Load raw/all.pkl (from load.py) into SQLite unfiltered, then run project.sql."""
import pandas as pd, sqlite3
d = pd.read_pickle('raw/all.pkl')
d['ts'] = pd.to_datetime(d.ts).dt.strftime('%Y-%m-%d %H:%M:%S')
d['invoice'] = d.invoice.astype(str); d['stock'] = d.stock.astype(str)
with sqlite3.connect('raw/project.db') as c:
    d[['sheet','invoice','stock','descr','qty','ts','price','cust','country']].to_sql('raw_lines', c, if_exists='replace', index=False)
    c.executescript(open('project.sql').read())
    for t in ('sales','product_month','price_change','comparison'):
        print(t, c.execute(f'select count(*) from {t}').fetchone()[0])
    print(c.execute('select month,count(*),sum(new_price>old_price) from price_change group by month').fetchall())
    print(c.execute('select * from result_orders').fetchall())
