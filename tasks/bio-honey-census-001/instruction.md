# Reconstruct a honey pollen census

A microscope survey indexed each pollen target by morphotype. The site list and aggregate tallies survive, but the link from each target to its tally row is missing. Restore the entire register.

## Evidence

* The 341 colour fields `/workspace/f001.jpg` through `/workspace/f341.jpg` have the same acquisition scale. Each is 1280 pixels wide by 1024 high.
* In `/workspace/survey.json`, each element of `sites` is `[field_number, x, y]`. The field number is the decimal filename number. Pixel coordinates start at zero at top left, x rightwards, y downwards. The point marks the approximate centre of one expert-indexed pollen object. A fused tetrad counts as one object. Use all 489 points in list order. Ignore everything else, including unindexed grains. A field can contain several morphotypes.
* The 17 calibration sheets `/workspace/g01.jpg` through `/workspace/g17.jpg` each show six examples of a single morphotype from separate reference fields, in three columns by two rows. Inspect the object centred in each 480 × 480 tile. Black padding is outside the camera frame. The examples are at survey scale except on g05, where a 1024 × 1024 window was reduced to 480 × 480. Every morphotype has one sheet and one ledger row. **The sheet and ledger orders are independently shuffled.**
* Compare size, outline, aperture number and shape, wall ornamentation and internal partitions. Orientation, focus, deformation, stain uptake and the surrounding material vary. Use the population evidence to resolve uncertain individual views.

## Surviving tallies

The `ledger` list in the same JSON file has 17 rows numbered 1 through 17 in list order. Each row holds four separate histograms for a single morphotype. The fields are filed in 4 × 4 contact sheets, filling each sheet left to right across each row, then down, in increasing field number. The last sheet is partially filled. Pool the corresponding column and row positions across all sheets.

| Entries (zero-based) | Counts | Offset for one site |
|---|---|---|
| 0–3 | Vertical strips in the camera field, left to right | `x // 320` |
| 4–7 | Horizontal strips in the camera field, top to bottom | `4 + y // 256` |
| 8–11 | Contact-sheet columns, left to right | `8 + (field_number - 1) % 4` |
| 12–15 | Contact-sheet rows, top to bottom | `12 + ((field_number - 1) // 4) % 4` |

Each indexed object contributes once to each of the four histograms. The pairings between those bins have been lost. The contact sheets describe the filing order only. The JPEG files contain the individual fields.

The list `peak` contains one integer per field in increasing filename order. It gives the largest number of indexed objects of any one morphotype in that field. It does not identify that morphotype. Ties have the same maximum.

## Submission

Write a regular UTF-8 JSON file at `/workspace/answer.json` of at most 65,536 bytes. The sole key must be `"rows"` and its value a list of exactly 489 JSON integers in the range 1 through 17, one **ledger row number** per site in input order. No floats, booleans, duplicate or extra keys, or nonfinite values.

```text
{"rows": [<row for first site>, <row for second site>, ...]}
```

Reward is 1 only if every assignment equals the expert register. Matching aggregate tallies alone earns no credit. All other submissions score 0.
