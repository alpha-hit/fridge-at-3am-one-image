# The Fridge at 3 A.M. — Night-Shift Butter

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/alpha-hit/fridge-at-3am-one-image/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/alpha-hit/fridge-at-3am-one-image/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

One image for make.fun's **"One Image: The Fridge at 3 A.M."** bounty
($2 in USDC): [bounty page](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d).

## The concept

The butter is on night-shift patrol. Wearing a little guard's cap with a
star badge and holding a torch, it sweeps a beam of light across the shelf
— and catches the chocolate cake red-handed: a big bite taken out of it,
crumbs all over the plate, the fork still stuck in the top, wide guilty
eyes and a sweat drop. Around them the rest of the fridge sleeps or
watches: the milk carton dozes with little "z"s, the eggs in their carton
stare at the scene, the pickles and jam keep out of it. A small wall
clock reads 3:00 — the only text in the image.

One frame, one joke, told by the food itself: caught in the act.

## How to run

```sh
python3 main.py            # writes fridge-3am.png (1024x1024)
python3 main.py --out out.png
```

Python 3 with Pillow (`pip install Pillow`). No network, no external
assets — every shape, face and prop is drawn in code. The output is
fully deterministic: the same PNG bytes on every run (fixed geometry,
fixed palette, fixed seed).

![The Fridge at 3 A.M.](fridge-3am.png)
