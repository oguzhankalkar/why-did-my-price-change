import pandas as pd,sqlite3
x=pd.read_excel('raw/online_retail_II.xlsx',sheet_name=None,dtype={'Invoice':str,'StockCode':str})
for k,v in x.items(): print(k,v.shape,v.InvoiceDate.min(),v.InvoiceDate.max())
d=pd.concat([v.assign(sheet=k) for k,v in x.items()]);d.columns=['invoice','stock','descr','qty','ts','price','cust','country','sheet']
d.to_pickle('raw/all.pkl');print(d.dtypes,d.head(),d.isna().sum(),sep='\n')
