-- Why did my price change?  SQLite 3.35 or newer, with LN and EXP.
-- Input: table raw_lines(sheet, invoice, stock, descr, qty, ts, price, cust, country)
--        ts is text 'YYYY-MM-DD HH:MM:SS'. Loaded by run_sql.py, nothing filtered there.
-- Data: UCI Online Retail II (Chen, D.), CC BY 4.0.
-- Rulings 1 to 5 of the plan are marked where they apply.

DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS product_month;
DROP TABLE IF EXISTS price_change;
DROP TABLE IF EXISTS comparison;
DROP TABLE IF EXISTS product_window;

-- Ruling 1: clean sales. DISTINCT leaves out the sheet, so an exact copy counts once.
CREATE TABLE sales AS
WITH first_sheet AS (
  SELECT MAX(ts) AS last_ts FROM raw_lines WHERE sheet = 'Year 2009-2010'
)
SELECT DISTINCT invoice, stock, descr, qty, ts, price, cust,
       CAST(substr(ts,1,4) AS INTEGER) * 12 + CAST(substr(ts,6,2) AS INTEGER) AS mi
FROM raw_lines
WHERE NOT (sheet = 'Year 2010-2011'                       -- the sheets overlap in Dec 2010
           AND ts <= (SELECT last_ts FROM first_sheet)
           AND invoice IN (SELECT invoice FROM raw_lines WHERE sheet = 'Year 2009-2010'))
  AND country = 'United Kingdom'
  AND cust IS NOT NULL
  AND invoice GLOB '[0-9]*'                               -- no cancellations, no adjustments
  AND qty > 0 AND price > 0
  AND (stock GLOB '[0-9][0-9][0-9][0-9][0-9]'             -- no postage, fees, manual rows
    OR stock GLOB '[0-9][0-9][0-9][0-9][0-9][A-Za-z]'
    OR stock GLOB '[0-9][0-9][0-9][0-9][0-9][A-Za-z][A-Za-z]');
CREATE INDEX ix_sales ON sales(stock, mi);

-- Ruling 2: list price = most common price of the month (a tie goes to the lower price).
CREATE TABLE product_month AS
WITH p AS (
  SELECT stock, mi, price,
         ROW_NUMBER() OVER (PARTITION BY stock, mi ORDER BY COUNT(*) DESC, price) AS rn
  FROM sales GROUP BY stock, mi, price
), t AS (
  SELECT stock, mi, COUNT(DISTINCT invoice) AS orders,
         SUM(qty) AS units, SUM(qty * price) AS revenue
  FROM sales GROUP BY stock, mi
)
SELECT t.*, p.price AS list_price
FROM t JOIN p ON p.stock = t.stock AND p.mi = t.mi AND p.rn = 1;
CREATE UNIQUE INDEX ix_pm ON product_month(stock, mi);

-- Ruling 3: a move of 5% or more, old price held 3 months before, new price 3 months after.
-- All six months need at least 10 orders.
CREATE TABLE price_change AS
SELECT b1.stock, b1.mi + 1 AS mi,
       printf('%04d-%02d', b1.mi / 12, b1.mi % 12 + 1) AS month,
       b1.list_price AS old_price, a1.list_price AS new_price
FROM product_month b1
JOIN product_month b2 ON b2.stock = b1.stock AND b2.mi = b1.mi - 1 AND b2.orders >= 10
JOIN product_month b3 ON b3.stock = b1.stock AND b3.mi = b1.mi - 2 AND b3.orders >= 10
JOIN product_month a1 ON a1.stock = b1.stock AND a1.mi = b1.mi + 1 AND a1.orders >= 10
JOIN product_month a2 ON a2.stock = b1.stock AND a2.mi = b1.mi + 2 AND a2.orders >= 10
JOIN product_month a3 ON a3.stock = b1.stock AND a3.mi = b1.mi + 3 AND a3.orders >= 10
WHERE b1.orders >= 10
  AND ABS(a1.list_price / b1.list_price - 1) >= 0.05
  AND ABS(b2.list_price / b1.list_price - 1) < 0.01
  AND ABS(b3.list_price / b1.list_price - 1) < 0.01
  AND ABS(a2.list_price / a1.list_price - 1) < 0.01
  AND ABS(a3.list_price / a1.list_price - 1) < 0.01;

-- Ruling 4: same six months, list price within 1% of the month before the change.
CREATE TABLE comparison AS
SELECT w.mi, r.stock
FROM (SELECT DISTINCT mi FROM price_change) w
JOIN product_month r ON r.mi = w.mi - 1
JOIN product_month x ON x.stock = r.stock AND x.mi BETWEEN w.mi - 3 AND w.mi + 2
WHERE x.orders >= 10 AND ABS(x.list_price / r.list_price - 1) < 0.01
GROUP BY w.mi, r.stock
HAVING COUNT(*) = 6;

-- Ruling 5: 3 months before and 3 months after, for both groups.
CREATE TABLE product_window AS
WITH g AS (
  SELECT mi, stock, 'changed' AS grp FROM price_change
  UNION ALL SELECT mi, stock, 'comparison' FROM comparison
)
SELECT g.mi, g.stock, g.grp,
  SUM(CASE WHEN x.mi <  g.mi THEN x.orders  ELSE 0 END) AS orders_before,
  SUM(CASE WHEN x.mi >= g.mi THEN x.orders  ELSE 0 END) AS orders_after,
  SUM(CASE WHEN x.mi <  g.mi THEN x.units   ELSE 0 END) AS units_before,
  SUM(CASE WHEN x.mi >= g.mi THEN x.units   ELSE 0 END) AS units_after,
  SUM(CASE WHEN x.mi <  g.mi THEN x.revenue ELSE 0 END) AS revenue_before,
  SUM(CASE WHEN x.mi >= g.mi THEN x.revenue ELSE 0 END) AS revenue_after
FROM g JOIN product_month x ON x.stock = g.stock AND x.mi BETWEEN g.mi - 3 AND g.mi + 2
GROUP BY g.mi, g.stock, g.grp;

-- Result for orders per wave, as a share: -0.10 means 10% behind the comparison group.
-- 'all' weights every price rise the same. Ranges come from the bootstrap in analysis.py.
DROP VIEW IF EXISTS result_orders;
CREATE VIEW result_orders AS
WITH l AS (
  SELECT mi, stock, grp, LN(1.0 * orders_after / orders_before) AS lg FROM product_window
), c AS (
  SELECT mi, AVG(lg) AS base FROM l WHERE grp = 'comparison' GROUP BY mi
), r AS (
  SELECT l.mi, l.lg - c.base AS rel FROM l JOIN c ON c.mi = l.mi WHERE l.grp = 'changed'
)
SELECT printf('%04d-%02d', (mi - 1) / 12, (mi - 1) % 12 + 1) AS wave,
       COUNT(*) AS price_rises, ROUND(EXP(AVG(rel)) - 1, 4) AS orders_relative
FROM r GROUP BY mi
UNION ALL
SELECT 'all', COUNT(*), ROUND(EXP(AVG(rel)) - 1, 4) FROM r;
