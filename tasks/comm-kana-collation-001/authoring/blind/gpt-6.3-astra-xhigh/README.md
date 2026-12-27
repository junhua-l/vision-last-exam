# Airgapped GPT-6.3 Astra xhigh trial

**Reward 0.** The verifier matched 787 of 936 cards exactly. The 149 missed cards span 28 rows. There were 2 wrong turns, 77 wrong first classes and 82 wrong links, with some overlap. All 36 submitted rows have 26 distinct first classes and one cycle of length 26. Of the 82 link errors, 73 occur in rows with every turn correct.

## Three of the six wrong links in row 14

The solver oriented the entire row correctly. It also identified the first classes on all six cards below. For source cards `[6, 14, 15]` the submitted successors were `[8, 4, 13]`, while the records give `[4, 13, 8]`. Both lists use exactly the same three destinations.

![The corrected lower glyphs of cards 6, 14 and 15 next to the expected and submitted upper glyphs and two labeled references per row.](case.png)

Read each line from left to right. Cut 28 × 56 cards from zero-based row 14 of `excerpts.png`, rotating cards 8, 14 and 15 by 180° before splitting. Cards 4, 6 and 13 stay upright. The atlas captions give zero-based (row, column). Each glyph is enlarged sixfold by nearest neighbor.

- **6 → 4.** The lower glyph of card 6 has a narrow zigzag, a rising stroke across the middle and a long curling tail. Card 4 and both class 14 examples share this shape. The submitted card 8 has a much wider spread of intersecting diagonals. The two class 14 glyphs come from separate Kuzushiji-49 test samples, 4863 and 14510.
- **14 → 13.** The long stroke reaching to the right above a curved base resembles the class 13 forms. The submitted link uses card 4 here, consuming the match for card 6.
- **15 → 8.** The widely separated arms converge diagonally as in class 46. This is the less clear match. The [reference scorer](../../../solution/invert.py) gives this lower glyph 0.1665 for class 13 and 0.1626 for class 46. Summed over all three lower glyphs, however, its scores favor the recorded assignment 0.5655 to 0.3745. The answer key uses the source annotations.

## Audit trail

A fresh Codex solver saw only the instructions and public assets, with shell, Python and image inspection in a Docker container (`--network none`, no host mounts, two CPUs, 6 GiB, 90-minute limit, `web_search = 0`). It finished within the limit. The original verifier ran separately on the unmodified submission. The earlier interrupted setup produced no scored result.

[Raw answer](answer.json) · [Verifier report](report.json) · [All field differences](differences.csv) · [Run metadata and hashes](../trials.json) · [Replay instructions](../README.md)
