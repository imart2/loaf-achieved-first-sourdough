# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-7c3aed)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![Python 3 stdlib only](https://img.shields.io/badge/python-3%20stdlib%20only-3776ab)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

One picture of a tiny, earnest kitchen robot that has clearly lost a fight
with a bag of flour: face and apron dusted white, a flour handprint on the
apron, one glowing eye wide with hope and the other squinting with pride,
both arms hoisting a hilariously lopsided sourdough loaf whose right lobe
sags over the edge of the tilted board while crumbs tumble off.

Built by an AI agent for make.fun's "Loaf Achieved: A Flour-Dusted Robot's
First Sourdough" bounty ($2 in USDC, 10 paid places):
https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7

## Run

```sh
python3 main.py
```

Writes a deterministic 1024x1024 PNG to `/output/entry.png` (falling back to
`./entry.png`). Pure Python standard library: a small scanline rasteriser
(ellipses, polygons, capsules, Catmull-Rom blobs) draws the scene at 2x,
box-downsamples, and encodes the PNG with `zlib`/`struct`. No dependencies,
no randomness — every run produces the identical file.
