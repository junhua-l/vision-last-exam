# Airgapped GPT-6.3 Astra xhigh trial

**Reward 0.** The verifier accepted the file and matched 937 of 960 bins exactly. The 23 missed bins span 16 racks. There were 5 wrong categories, 13 wrong slots and 8 wrong origins. A bin can have several errors. All 240 submitted origin lists are permutations with no fixed points.

## Two correct slots with the sources reversed

On rack 110 the submission got all four home categories `[3, 4, 6, 2]` and all four misplaced slots `[2, 2, 2, 2]` right. It gave origins `[3, 0, 1, 2]`. The recorded origins are `[3, 2, 1, 0]`. Both routes are legal. The difference is which garment came from the dress bin and which came from the shirt bin.

![Rack 110. The two incoming garments next to the retained items in their source bins and labeled guides.](case.png)

Each caption gives the sheet and zero-based (row, column). These are 28 × 28 input tiles enlarged sixfold by nearest neighbor.

- **Bin 3, slot 2.** The pale garment has narrow sleeves separated from the body by black gaps. The body continues well below the cuffs to a slightly flared hem. Compare the two dresses left in bin 0 and the last two guide examples in the lower row. The submission assigned it to bin 2 (Shirt).
- **Bin 1, slot 2.** The checked pattern and short, projecting sleeves resemble the first shirt in bin 2 and the upper guide examples. Its long body alone is ambiguous. Once bin 0 supplies the dress to bin 3, only bin 2 can supply this item, as bins 1 and 3 already supply the other two items.

The public reference method makes the ambiguity measurable. For the checked garment alone, `classify` in [invert.py](../../../solution/invert.py) scores Dress 0.4361 and Shirt 0.3442. For the pale garment it scores Dress 0.8507 and Shirt −0.2001. Summing over the two assignments gives 1.1948 for the recorded route and 0.2360 for the submitted route. The scores compare routes on an uncalibrated scale. The independent Fashion-MNIST test records are 3334 (Shirt) and 1810 (Dress), respectively.

## Audit trail

A fresh Codex solver saw only the instructions and public assets, with shell, Python and image inspection in a Docker container (`--network none`, no host mounts, two CPUs, 6 GiB, 90-minute limit, `web_search = 0`). It finished within the limit. The original verifier ran separately on the unmodified submission. The earlier interrupted setup produced no scored result.

[Raw answer](answer.json) · [Verifier report](report.json) · [All field differences](differences.csv) · [Run metadata and hashes](../trials.json) · [Replay instructions](../README.md)
