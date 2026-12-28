# GPT-6.3 Astra xhigh on the revised inventory

**Reward 0.** One fresh airgapped attempt on [version 0.4.1](https://github.com/junhua-l/vision-last-exam/tree/52c5bd76c9373defcf7ea92dc4f530b1c9af4ccc/tasks/ind-bin-swaps-001) matched 953 of 960 bins and 236 of 240 racks. All seven [review cases](../../slot-audit.md) were fully correct. The previous xhigh attempt saw different images, so the difference in scores cannot isolate the effect of the substitutions.

The solver received only the instruction and five sheets in an isolated container with no network, no host mounts and `web_search = 0`. It finished within the 90-minute limit and submitted valid routes on all 240 racks. The unchanged verifier found 3 category, 4 slot and 5 origin errors across 7 bins. Some overlap.

![Two missed slots and reference examples, enlarged sixfold by nearest neighbor.](case.png)

- **42/1** (`stock0.png`, row 42, columns 3–5). The home category and incoming source were correct. Both left and middle items are sleeveless. The left item's patterned, fitted body resembles the sleeveless Shirt guide at (4, 7). The middle item has a relatively plain continuous front and narrow straps like the T-shirt/top example at (0, 6). This is a close visual distinction. With the two categories fixed, the guide-only SVM favors the recorded middle position over the submitted left by 0.905. The external log-score gap is 2.000.
- **176/1** (`stock2.png`, row 16, columns 3–5). The solver put the incoming coat in the middle and called the home category Pullover. The broad folded collar and layered front on the left resemble the Coat references. The middle garment has a narrower neckline and smoother body. The recorded home class is Shirt. The guide-only slot gap is 1.283.
- **219/1 and 219/2.** All categories and slots were correct. The solver swapped the sources for the pale shirt in bin 1 and the patterned pullover in bin 2. Both routes are legal.
- **236/0, 236/1 and 236/3.** The solver exchanged the home classes of bins 1 and 3, changed both slots, and assigned three incorrect origins.

The [independent check](../../audit.py) favored every recorded slot in the seven missed bins with categories and routes held fixed. Six remained correct in all 80 single-guide omissions and 236/3 in 78 of 80. Catalog labels define the key. These comparisons show the residual difficulty of inferring them from the supplied images.

[Raw submission](answer.json) · [Verifier report](report.json) · [All differences](differences.csv) · [Input hashes](../inputs.sha256) · [Run metadata](../trials.json) · [Replay instructions](../README.md#replay)
