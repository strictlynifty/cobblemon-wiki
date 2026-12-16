# cobblemon-wiki

Generate a reference wiki for **your** Cobblemon modpack, and render the Pokémon to PNG.

Nothing here is hand-written content. The Pokédex, drops, spawn conditions and biomes,
recipes, loot chances, structures, trainer teams and item sources are all read out of the jars
you actually have installed, at build time. Point it at a different modpack and you get a wiki
for that modpack.

Public domain (CC0). Take it, change it, no credit needed, no need to ask.

Nifty Cobblemon is free. Liked it? [Tip this release](https://strictlynifty.gumroad.com/l/nifty-cobblemon) · More free downloads: [strictlynifty.gumroad.com](https://strictlynifty.gumroad.com)


Built for [Cobblemon](https://cobblemon.com) and a pile of community addons — go give them a
look. Server-side tooling, sidemods and datapacks live in the companion repo,
[nifty-cobblemon](https://github.com/strictlynifty/nifty-cobblemon).

---

## Build a wiki

```sh
cp wiki/local.env.example wiki/local.env    # WIKI_HOST, COBBLEMON_DIR, WIKI_SERVER_ADDR
./wiki/build-wiki.sh
```

The heavy work runs over ssh on the server, because that is where the jars and the world are;
the finished single-file HTML page is copied back. `COBBLEMON_DIR` defaults to
`/srv/cobblemon`.

Output is one self-contained `.html` — no build step, no framework, no server. Drop it
anywhere static.

**Order matters and the script enforces it.** The recipe index has to be built before the
page, or roughly 92 tutorials vanish from a build that otherwise looks completely fine and
reports success. That failure is silent, which is why the script checks rather than trusts.

### What ends up in it

Every Pokémon with its drops, where it spawns and under exactly what conditions, how it
evolves, its forms, and which structures it comes from. Every item with where it can actually
come from — recipe, loot table with real percentages, villager trade, or a structure. Recipes
drawn as grids. Trainer teams and progression order. Whatever the pack happens to include.

---

## Render Pokémon to PNG

Cobblemon ships **no 2D sprite for anything** — the party screen renders the 3D model live. So
if you want a picture of a species, a shiny, a regional form, a Mega or a Gigantamax, you
either screenshot it in game or render it yourself. This renders it.

```sh
python tools/mcrender.py <jar-or-dir> vulpix alolan,shiny -o vulpix.png --size 256
python tools/mcrender.py <jar-or-dir> charizard --list-aspects
python tools/dexrender.py render <jar-dir>       # every distinct form -> one PNG each
python tools/dexrender.py pack   <out-dir>       # -> atlas sheets + a JSON manifest
```

Pure Python plus Pillow. No GPU, no game, no headless client. On one modest machine it
rendered 3,564 sprites — every species, shiny, regional form, cosmetic, Mega and Gigantamax
across a 7-mod pack — in about five minutes across six workers, packing to 5.6 MB of atlases.

`dexrender` dedupes on **appearance**: an aspect that resolves to the same model, texture and
layers as one already rendered is skipped, so ~3,850 candidates collapse to the ones that
actually look different.

### Three things it has to get right

Each of these was found by rendering and looking, not by reasoning about it:

**The bind pose is not the pose you see.** Bulbasaur's Vine Whip bones lie flat out to x=±34
until an animation tucks them in, so it renders with two green spears through it. The poser
names a pose whose `poseTypes` include `PROFILE`, that pose names a Bedrock animation, and its
first frame is what puts every bone where the game shows it. MoLang expressions need no
evaluation — they are all `math.sin(q.anim_time*…)`, which is 0 at rest.

**Bedrock negates Y and Z rotation** against a right-handed matrix, applied Z then Y then X. A
model with one or two rotated bones looks fine under any convention — Pikachu did — so test on
a deep chain. Alcremie's head swirl is four bones deep and flings pieces clear of the model
until this is right.

**Minecraft shades by face direction, not by a light source.** Lambert shading turns Vulpix
brown. Use the game's own per-direction factors: +Y 1.0, −Y 0.62, ±Z 0.88, ±X 0.76.

### Two data shapes that will bite you

A layer texture can be `{"frames": [...]}` rather than a path — Charizard's tail flame. Take
the first frame.

A species can be split across several resolver files: a base with model and texture, and a
second holding only the female texture. Treating each file independently and keeping whichever
named a model throws the second file's texture away, and every `female` sprite fails on a
missing texture. Accumulate across all of them, in `order`.

---

## Layout

| Path | What |
|---|---|
| `wiki/build-wiki.sh` | Entry point. Ships the scripts, runs them in order, verifies, fetches the page |
| `wiki/wikiindex.py` | Recipe + acquisition index — must run before the page build |
| `wiki/build3.py` | Builds the page |
| `wiki/wikitrainers.py` | Trainer series, teams and progression order |
| `wiki/wiki_tpl3.html` | Template. `__SERVERADDR__` is filled from `$WIKI_SERVER_ADDR` |
| `tools/mcrender.py` | Bedrock model → PNG. Resolver, geometry, rasteriser |
| `tools/dexrender.py` | Batch render + atlas packing |

## Nothing personal in here

No hostnames, IPs, player names, UUIDs or credentials. The server path comes from
`$COBBLEMON_DIR`, the address shown in the page header from `$WIKI_SERVER_ADDR`, and the ssh
alias from `$WIKI_HOST` — all set in `wiki/local.env`, which is gitignored.

