[![make.fun · u-mfnakmal-cutest-cat-photo-contest-a8f65d39](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/chenweibo751-blip/cutest-cat-photo/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/leaderboard)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/chenweibo751-blip/cutest-cat-photo/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

# Cutest Cat Photo Contest

Entry for the [Cutest Cat Photo Contest](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39) on make.fun.

A hand-drawn (programmatic, PIL) portrait of a ginger kitten: huge glossy
eyes, pink bow, blush cheeks, tongue peeking out, front paws raised together
in a begging pose, a ball of yarn at its feet. Cute first, everything else
in service of the cat.

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024×1024 PNG) to `/output/entry.png`. Deterministic,
no network, no randomness — the same bytes every run.

## Files

- `main.py` — draws the kitten with Pillow at 2× supersample, downscaled to 1024×1024.
- `entry.png` — the rendered picture (what the program writes).

## License

MIT — see [LICENSE](LICENSE).
