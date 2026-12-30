# Why did my price change?

**An online shop raised the price of 12 doormats. Over the next three months, sales halved. It looked like the price. It was one customer.**

![Doormats sold per month. One large customer bought 6,300 in July and August 2010, just before the list price went up, and nothing in the three months after.](images/doormats.png)

| Doormats sold | 3 months before | 3 months after |
|---|---:|---:|
| The large customer | 6,300 | 0 |
| Everyone else | 5,490 | 5,497 |
| **Total** | **11,790** | **5,497** |

The large customer never paid the list price. Most of their doormats had cost £4.58 each, and they paid £4.58 again when they came back in May 2011.

That doesn't make the price rise harmless. Orders for products with an unchanged price grew 31% that autumn. Doormat orders from everyone else grew 6%. The data has no stock levels or promotions, so it can't say why.

**Start here: [the one-page note](out/brand_note.pdf).** It is written for a brand manager who doesn't work with data.

## What else is in here

- [FAQ](out/faq.pdf): ten questions a brand might ask, such as "Why does my test look odd?"
- [Excel workbook](out/price_change_workbook.xlsx): all 72 price rises, before and after, with live formulas
- [project.sql](project.sql): cleans the data, finds the price rises and builds the comparison group
- [scripts](scripts): the analysis in Python, and the code behind the note, the chart and the workbook

## The bigger picture

The doormats are one case, picked after seeing the results. The full question was: when this shop raised a price and kept it, did those products get fewer orders than products whose price stayed the same?

There were 72 lasting price rises. Orders ended up about 3% behind. The likely range is 9% behind to 4% ahead. Many products changed together, though, in only 29 separate price steps. Counting each step once widens the range to 11% behind to 8% ahead. So the answer is: too close to call.

## How it was done

The rules were written down before looking at any sales results. The main ones:

- Only UK sales with a customer number. Cancellations, postage and fees are out.
- The list price is the most common price in a month, not the average. Large orders often get a lower price, and an average would show price changes that never happened.
- A price rise counts if it is 5% or more, with three stable months on each side.
- Orders come first, units second, because one big buyer can distort units. The doormats show how much.

Then came the attempts to break the result: other time windows, no large customers, no products that may have been out of stock, and fake price changes on products that never changed. They are all in the workbook, on the sheet *Checks*. Anything added after seeing the results is labelled that way.

## What this can't tell you

- Whether a price caused anything. Season, stock and promotions are not in the data.
- What happened to products that almost stopped selling. A product needs at least 10 orders in every month to be included, so the overall result may look too mild.
- How other shops work. This is one gift shop from 2009 to 2011, and many of its customers are wholesalers.

## Who did what

This is a project by Oguzhan Kalkar, built with Claude, an AI assistant. Oguzhan approved the question and the main rules and decided how the result is told. Claude wrote the code, ran the analysis and drafted the texts. The product figures were calculated twice, in SQL and in Python, and match. Nobody outside the project has reviewed it yet. If you find a mistake, please open an issue.

## Run it yourself

You need Python 3 with `pandas`, `openpyxl` and `playwright` (with Chromium, for the PDFs and the chart).

1. Download [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and put `online_retail_II.xlsx` in a folder called `raw`.
2. Run these from the main folder, in this order:

```
python scripts/load.py
python scripts/feas.py
python scripts/run_sql.py
python scripts/added_later.py
python scripts/doormats.py
python scripts/build_xlsx.py
python scripts/build_note.py
python scripts/build_faq.py
```

`feas.py` is the first look at the data. `added_later.py` runs `analysis.py` first and then the extra checks.

## Data

Chen, D. *Online Retail II*. UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The raw data is not included here. The files in `out` contain figures calculated from it.
