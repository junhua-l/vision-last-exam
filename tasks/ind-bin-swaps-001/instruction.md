A clothing sorter has misrouted products on 240 racks. Audit each rack using the five grayscale sheets in `/workspace`.

Each rack started with four bins. Each bin held three products of one catalog category, and the four categories on a rack were distinct. The fifth category was absent and can differ between racks. The sorter removed exactly one product from **each** bin and sent it to a different bin on that same rack. Each bin received exactly one product. The routing can consist of two reciprocal pairs or one directed four-bin cycle. The three products in each bin were then shuffled.

For every bin, recover its original category, the current position of its one misplaced product, and the **source bin from which that product came**. In a four-bin cycle this is different from the destination of the product sent away.

All indices start at zero. Read rows from top to bottom and columns from left to right. Each tile is a 28 × 28 pixel product image. There are no gutters, labels or borders between tiles.

* `guide0.png` and `guide1.png` have five rows and eight columns each. The same row across both sheets gives 16 labeled examples of one catalog category. Catalog styles can overlap visually. Use the category IDs in this table, which are not consecutive row numbers.

| Guide row | Category ID | Catalog name |
| --- | --- | --- |
| 0 | 0 | T-shirt/top |
| 1 | 2 | Pullover |
| 2 | 3 | Dress |
| 3 | 4 | Coat |
| 4 | 6 | Shirt |

* `stock0.png`, `stock1.png` and `stock2.png` show the bins after sorting. Each sheet has 80 rows and 12 columns. Row `r` on sheet `stockp.png` represents global rack `80*p + r`. Its column `3*b + s` shows position `s` in bin `b`.

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 65,536 bytes. Supply exactly three keys. Each value must be a list of 240 lists of four integers, indexed first by global rack and then by the bin being audited.

* `category` — original category ID of the bin (0, 2, 3, 4 or 6).
* `slot` — position of the misplaced product in that bin (0, 1 or 2).
* `origin` — bin it came from on that rack (0, 1, 2 or 3).

Do not use duplicate keys, floating point values, booleans or extra fields. Reward is 1 only if all entries exactly match the catalog records and routing for all racks. Otherwise it is 0.
