Restore the split records of a satellite land-cover archive. Identify the stored companion, scan direction and original scene label for every west strip. The images are real Sentinel-2 chips from the EuroSAT RGB collection. The archive layout and scan direction changes are simulated.

The files are under /workspace/. All indices start at zero. Mosaics have no gaps or borders. Count rows from the top down and columns from left to right.

- classes.json lists the ten archive class names in class ID order.
- atlas0.png through atlas9.png are labeled reference mosaics. Each contains 10 rows of 20 complete 64 × 64 pixel scenes of the class indicated by the filename. No query chip appears in the atlases.
- west.png and east.png each contain 100 rows of 20 strips. Each strip is 32 pixels wide and 64 high. Row r of the two mosaics holds the two halves of the same 20 scenes in independently shuffled orders.

Each original 64 × 64 scene was split exactly down the center, columns 0 through 31 in west.png and 32 through 63 in east.png. West strips retain the original orientation. Each east strip was independently stored either in its original orientation or upside down by reversing only the order of its 64 pixel rows. No pixel columns were reversed. The split and storage process lost no pixels and made no color changes.

Each scene has one archive label for the entire chip. Mixed terrain can occur within a scene, and a road or river need not extend into both halves. Use the supplied example images to infer the original labels. A class may occur repeatedly or be absent in any row. No class inventory is given.

Write /workspace/answer.json as a single JSON object with the sole key "strips". Its value must have 100 arrays in row order. Each array must have 20 triples in west strip column order. A triple [e, f, c] specifies

- e, the column of the matching east strip in that same row, from 0 to 19 inclusive
- f, 0 if the east strip is already upright and 1 if its pixel rows must be reversed
- c, the original whole-scene class ID from 0 to 9 inclusive.

Every east column must be used exactly once per row. Use JSON integers only in the arrays. No duplicate keys, extra fields or booleans. The file must be at most 64 KiB. Every pairing, orientation and label must be correct for reward 1.
