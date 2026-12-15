# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/kkker-yeran/makefun-deny-everything-dog/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/kkker-yeran/makefun-deny-everything-dog/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)


[![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An editorial cartoon of a golden retriever planted proudly in the middle of
an exploded sofa cushion — white fluff everywhere, burst seam, torn fabric
flaps, and the unshakeable calm of a dog certain that nothing happened.
The picture carries the joke alone: where the dog sits, the drift of
stuffing, and a serene, sideways, blameless gaze (plus one piece of fluff
stuck to its nose, which it also denies).

## How it works

`main.py` is pure Python standard library — no dependencies, no embedded
image data. The scene is drawn procedurally (room, sofa, exploded cushion,
dog, and roughly a hundred stuffing puffs) into an RGB pixel buffer at 2×
resolution, box-downsampled for smooth edges, and written out with a small
hand-written PNG encoder (`zlib` + `struct`). The output is deterministic:
1024×1024, well under 1 MiB.

## Run

```sh
python3 main.py                  # writes /output/entry.png
python3 main.py --output out.png # writes to a path of your choice
```

## License

MIT — see [LICENSE](LICENSE).
