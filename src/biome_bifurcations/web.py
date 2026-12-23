# Copyright (c) 2026 Devansh Lodha
# SPDX-License-Identifier: MIT

"""Pictures and data for the README and the web page.

The README shows the title as a picture (savanna and forest under the same rain), two figures of
the slides, the model diagram, and the grass patterns as they form. Each still picture comes in
two versions, for a light page and for a dark one. The web page draws the land itself, from the
settled states and the shapes written here.
"""

import base64
import collections
import csv
import json
import re
from dataclasses import fields
from itertools import pairwise
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image

from biome_bifurcations import land, style
from biome_bifurcations.analysis import FIRE, kind
from biome_bifurcations.data import DATA
from biome_bifurcations.figures import maps, outcomes, sequence
from biome_bifurcations.figures.common import PRM, scale
from biome_bifurcations.model import cover, fire_spread
from biome_bifurcations.steady import State

if TYPE_CHECKING:
    from pathlib import Path

    from biome_bifurcations.model import Array

SEED = 12  # draws where trees stand and how outlines wobble
SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
HREF = f"{{{XLINK}}}href"
OFTEN = 4  # an outline drawn at least this many times is written once and then only referred to

FIGURES = ("spread", "sequence")  # figures of the slides that the README shows too

HALF, SKY = 800.0, 496.0  # the README's picture: width of each land, and height above the ground
RAIN_TOP, RAIN_BAND = 88.0, 98.0  # where its rain falls: distance from the top, and height
DROPS = 0.132  # raindrops per unit of width for WETTEST rain
WETTEST = 2000.0  # mm/yr, the most rain the web page offers
SAVANNA = [(150.0, 1.3), (426.0, 1.0), (706.0, 0.68)]  # its savanna trees: place, relative width
# Its line of flames: place, and height relative to the tallest.
FLAMES = [(474.0, 0.36), (505.0, 0.57), (540.0, 0.8), (580.0, 1.0), (618.0, 0.7), (650.0, 0.48)]
FOREST_TREES = 8

PAGE = 1200.0  # width of the land on the web page
PAGE_SAVANNA, PAGE_FOREST = 7, 12  # trees standing in it
INSET = 10.0  # keeps the crowns of its forest clear of the picture's sides
PAGE_FIRES = 2  # lines of flames, in the widest gaps between its savanna trees
WAIT = 10.0  # its savanna trees start to grow one after another, this much apart in size
SHOWN = 976  # rainfalls of the sweeps that the page shows, up to WETTEST

FINER, LEVELS = 3, 255  # film: pixels per patch along each side, and shades of grass
GAP = 36  # film: pixels between two maps
FRAME_MS, HOLD_MS = 65, 4000  # film: how long a frame shows, and the last one

# Every pale shade trades places with its deep one, and every light grey with its dark one, so a
# picture for a dark page needs no color outside the palette.
NIGHT = {
    "wash": "ink",
    "ink": "wash",
    "text": "hairline",
    "hairline": "text",
    "label": "data",
    "data": "label",
}


def _palette() -> dict[str, dict[str, str]]:
    """The locked palette: a color for each shade of each meaning."""
    meanings = {
        "water": style.WATER,
        "grass": style.GRASS,
        "trees": style.TREES,
        "fire": style.FIRE,
        "soil": style.SOIL,
        "neutral": style.NEUTRAL,
    }
    return {
        meaning: {shade.name: str(getattr(shades, shade.name)) for shade in fields(shades)}
        for meaning, shades in meanings.items()
    }


def night(picture: str) -> str:
    """A picture's SVG for a dark page."""
    trade = {
        color: shades[NIGHT.get(shade, shade)]
        for shades in _palette().values()
        for shade, color in shades.items()
    }
    return re.sub(r"#[0-9a-f]{6}\b", lambda found: trade.get(found[0], found[0]), picture)


def palette_css() -> str:
    """The palette as CSS variables, for the web page by day and by night."""

    def block(names: dict[str, str], indent: str = "") -> str:
        lines = [
            f"{indent}  --{meaning}-{shade}: {shades[names.get(shade, shade)]};"
            for meaning, shades in _palette().items()
            for shade in shades
        ]
        return "\n".join([f"{indent}:root {{", *lines, f"{indent}}}"])

    # The page itself turns dark too: its paper takes the darkest grey.
    dark = NIGHT | {"paper": "text", "hairline": "label"}
    return (
        "/* Written by `uv run biome web` from assets/palette.toml. */\n"
        f"{block({})}\n\n"
        f"@media (prefers-color-scheme: dark) {{\n{block(dark, '  ')}\n}}\n"
    )


def flat(picture: str) -> str:
    """An SVG with its embedded pictures unpacked and its repeated outlines kept once.

    Typst embeds a figure as an image inside the image, encoded as text, which some viewers
    refuse to show. Unpacked, a figure is plain outlines. White is the page itself, so it goes.
    """
    ET.register_namespace("", SVG)
    ET.register_namespace("xlink", XLINK)
    root = ET.fromstring(picture)  # noqa: S314 (Typst's own output)
    for parent in list(root.iter()):
        for i, child in enumerate(list(parent)):
            if child.tag == f"{{{SVG}}}image":
                packed = child.get(HREF, "").partition("base64,")[2]
                inner = ET.fromstring(base64.b64decode(packed))  # noqa: S314 (as above)
                for name in ("width", "height", "preserveAspectRatio"):
                    inner.set(name, child.get(name, ""))
                parent[i] = ET.Element(f"{{{SVG}}}g", transform=child.get("transform", ""))
                parent[i].append(inner)
    for parent in list(root.iter()):
        for child in list(parent):
            if child.get("fill") == style.NEUTRAL.paper:
                parent.remove(child)
    outlines = [each for each in root.iter(f"{{{SVG}}}path") if "id" not in each.attrib]
    counts = collections.Counter(each.get("d", "") for each in outlines)
    often = [d for d, count in counts.items() if count >= OFTEN]
    names = {d: f"outline{i}" for i, d in enumerate(often)}
    for each in outlines:
        name = names.get(each.get("d", ""))
        if name is not None:
            each.tag = f"{{{SVG}}}use"
            del each.attrib["d"]
            each.set(HREF, f"#{name}")
    once = ET.Element(f"{{{SVG}}}defs")
    once.extend(ET.Element(f"{{{SVG}}}path", id=name, d=d) for d, name in names.items())
    root.insert(0, once)
    text = ET.tostring(root, encoding="unicode")
    text = re.sub(r"\d+\.\d{3,}", lambda found: f"{float(found[0]):.4g}", text)
    return re.sub(r">\s+<", "><", text)


def _shape(color: str, data: str, transform: str = "") -> str:
    """One filled outline."""
    moved = f' transform="{transform}"' if transform else ""
    return f'<path fill="{color}"{moved} d="{data}"/>'


def _line(color: str, width: float, data: str) -> str:
    """One stroked line."""
    return (
        f'<path fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
        f'd="{data}"/>'
    )


def _drop(x: float, y: float) -> str:
    """A falling raindrop, as a short slanted line."""
    return land.path(("M", x, y), ("L", x - 5.0, y + 19.0))


def _ground(width: float, corner: float) -> str:
    """The soil in cross-section, its lower corners rounded."""
    deep, bend = land.SOIL_DEPTH, corner * (1.0 - land.ROUND)
    return land.path(
        ("M", 0.0, 0.0),
        ("L", width, 0.0),
        ("L", width, deep - corner),
        ("C", width, deep - bend, width - bend, deep, width - corner, deep),
        ("L", corner, deep),
        ("C", bend, deep, 0.0, deep - bend, 0.0, deep - corner),
        ("Z",),
    )


def state_at(rain: float, *, falling: bool) -> State:
    """The state the land holds at a rainfall (mm/yr) that has risen, or fallen, to it."""
    row = sequence.states()[int(falling), int(np.searchsorted(sequence.RAINS, rain))]
    return _state(rain, row)


def _state(rain: float, row: Array) -> State:
    """A settled state (O, w, G, T) with its tree cover and fire. Settled states are stable."""
    o, w, g, t = row.tolist()
    fire, trees = float(fire_spread(g, PRM)), float(cover(t, PRM))
    return State(rain / scale(), o, w, g, t, growth=-1.0, cover=trees, fire=fire)


def scene(*, rain: bool = True) -> str:
    """The title as a picture: one ground, the same rain, and the two lands it can hold."""
    rng = np.random.default_rng(SEED)
    savanna = state_at(outcomes.RAIN_MM, falling=False)
    forest = state_at(outcomes.RAIN_MM, falling=True)
    count = round(DROPS * HALF * outcomes.RAIN_MM / WETTEST)
    drops = land.raindrops(rng, count, HALF, RAIN_BAND) - (0.0, SKY - RAIN_TOP)
    margin = 8.0  # no drop is cut by an edge of the picture
    fall = [(x, y) for x, y in drops.tolist() if margin < x < HALF - margin]

    open_trees = land.stand(rng, SAVANNA, land.umbrella)
    closed_trees = land.stand(
        rng, land.scattered(rng, FOREST_TREES, HALF, 0.2), land.broadleaf, start=HALF
    )
    behind = land.between(rng, closed_trees, land.broadleaf)
    sizes = (
        land.crown_size(open_trees, savanna.cover, (0.0, HALF)),
        land.crown_size(closed_trees, forest.cover, (HALF, 2.0 * HALF)),
    )

    def grass_at(x: float) -> float:
        """Grass from one land to the other, easing over a short stretch at their border."""
        return savanna.g + (forest.g - savanna.g) / (1.0 + float(np.exp((HALF - x) / 9.0)))

    def tufts(shift: float, taller: float) -> str:
        places = np.arange(0.5 * land.TUFT + shift, 2.0 * HALF, land.TUFT).tolist()
        return "".join(
            f'<path transform="{land.grown(x, taller * grass_at(x))}" d="{land.tuft(rng)}"/>'
            for x in places
        )

    front = [(tree, sizes[0]) for tree in open_trees] + [(tree, sizes[1]) for tree in closed_trees]
    body = [
        _line(
            style.WATER.mark, 3.0, "".join(_drop(x + dx, y) for dx in (0.0, HALF) for x, y in fall)
        )
        if rain
        else "",
        f'<g fill="{style.GRASS.wash}">{tufts(0.4 * land.TUFT, 1.25)}</g>',
        *(_shape(style.TREES.wash, tree.crown, tree.standing(sizes[1])) for tree in behind),
        *(_shape(style.TREES.mark, tree.crown, tree.standing(size)) for tree, size in front),
        _shape(style.SOIL.wash, _ground(2.0 * HALF, 16.0)),
        *(_shape(style.TREES.mark, tree.roots, tree.rooted(size)) for tree, size in front),
        f'<g fill="{style.GRASS.mark}">{tufts(0.0, 1.0)}</g>',
        *_flames(savanna),
        _line(style.SOIL.mark, 3.0, land.path(("M", 0.0, 0.0), ("L", 2.0 * HALF, 0.0))),
    ]
    wide, high = f"{2.0 * HALF:.0f}", f"{SKY + land.SOIL_DEPTH:.0f}"
    return (
        f'<svg xmlns="{SVG}" viewBox="0 {-SKY:.0f} {wide} {high}" width="{wide}" height="{high}">'
        f"{''.join(body)}</svg>"
    )


def _burning(state: State) -> float:
    """How high flames stand, from 0 where fire starts to spread to 1 where it goes everywhere."""
    return max(0.0, (state.fire - FIRE) / (1.0 - FIRE))


def _flames(state: State) -> list[str]:
    """A line of flames, each in a pale glow."""
    tall = land.FLAME_HEIGHT * _burning(state)
    glow = [
        _shape(style.FIRE.wash, land.FLAME, land.rooted(x, 1.3 * tall * f, 1.26 * tall * f))
        for x, f in FLAMES
    ]
    core = [
        _shape(style.FIRE.mark, land.FLAME, land.rooted(x, 0.92 * tall * f, 0.92 * tall * f))
        for x, f in FLAMES
    ]
    return glow + core


def icon() -> str:
    """A savanna tree, as the web page's icon."""
    tree = _shape(style.TREES.mark, land.umbrella(np.random.default_rng(SEED)))
    return f'<svg xmlns="{SVG}" viewBox="-1.25 -2.55 2.5 2.6">{tree}</svg>'


def _name(state: State) -> str:
    """What the page calls a state."""
    names = {"bare": "desert", "grassy": "open woodland", "forest": "forest"}
    treeless = 100.0 * state.cover < sequence.TREELESS_COVER
    return names.get(kind(state), "grassland" if treeless else "savanna")


def page_land() -> str:
    """The web page's data: where the land settles along rainfall, and the shapes to draw it.

    A place's past matters only where the two sweeps differ, so the page keeps both: the state the
    land holds when rain has risen to its present value, and the one it holds when rain has fallen.
    """
    rng = np.random.default_rng(SEED)
    ends = (0.0, PAGE)
    drops = land.raindrops(rng, round(DROPS * PAGE), PAGE, RAIN_BAND)
    places = land.scattered(rng, PAGE_SAVANNA, PAGE, 0.15)
    savanna = land.stand(rng, places, land.umbrella, wait=WAIT)
    crowd = land.scattered(rng, PAGE_FOREST, PAGE - 2.0 * INSET, 0.2)
    forest = land.stand(rng, crowd, land.broadleaf, start=INSET)
    behind = land.between(rng, forest, land.broadleaf)
    line = FLAMES[1:-1]  # shorter than on the README, to fit between trees that stand closer
    middle = 0.5 * (line[0][0] + line[-1][0])
    widest = sorted(pairwise(savanna), key=lambda gap: gap[0].x - gap[1].x)[:PAGE_FIRES]
    flames = [
        [round(0.5 * (one.x + other.x) + x - middle, 1), tall]
        for one, other in widest
        for x, tall in line
    ]

    def along(rows: Array) -> dict[str, object]:
        """One sweep. The few runs that had not settled take their neighbor's state."""
        settled = ~np.isnan(rows[:, 0])
        rows = rows[settled][np.maximum(np.cumsum(settled) - 1, 0)]
        states = [_state(float(r), y) for r, y in zip(sequence.RAINS, rows, strict=False)]
        names = [_name(s) for s in states]
        return {
            "name": names,
            "grass": [round(s.g / land.THICK, 3) for s in states],
            "cover": [round(100.0 * s.cover, 2) for s in states],
            "fire": [round(_burning(s), 3) for s in states],
            "crowns": [
                round(land.crown_size(forest if n == "forest" else savanna, s.cover, ends), 2)
                for n, s in zip(names, states, strict=True)
            ],
        }

    rising, falling = sequence.states()[:, :SHOWN]
    up, down = sequence.tips()
    lows, highs = sorted(tip.after for tip in down), sorted(tip.before for tip in up)
    content = {
        "rain": {"first": sequence.RAINS[0], "step": sequence.RAINS[1] - sequence.RAINS[0]},
        "rising": along(rising),
        "falling": along(falling),
        "windows": [list(window) for window in zip(lows, highs, strict=True)],
        "land": {
            "width": PAGE,
            "soil": land.SOIL_DEPTH,
            "tuft": land.TUFT,
            "flameHeight": land.FLAME_HEIGHT,
            "fullRoots": land.FULL_ROOTS,
            "drops": np.round(drops, 1).tolist(),
            "tufts": [land.tuft(rng) for _ in range(12)],
            "flame": land.FLAME,
            "flames": flames,
            "savanna": [vars(tree) for tree in savanna],
            "forest": [vars(tree) for tree in forest],
            "behind": [vars(tree) for tree in behind],
        },
    }
    return json.dumps(content, separators=(",", ":"))


def finer(field: Array, times: int) -> Array:
    """The same maps sampled more finely. Each is a sum of waves, so nothing is invented."""
    pad = (times - 1) * field.shape[-1] // 2
    waves = np.fft.fftshift(np.fft.fft2(field), axes=(-2, -1))
    waves = np.pad(waves, [(0, 0)] * (field.ndim - 2) + [(pad, pad)] * 2)
    return np.asarray(np.fft.ifft2(np.fft.ifftshift(waves, axes=(-2, -1))).real * times**2)


def film(path: Path, still: Path) -> None:
    """The grass patterns as they form, side by side, and their last frame as a still."""
    runs = maps.film()
    top = float(runs[:, -1].max())  # the same shades as in the report's maps
    shade = np.clip(finer(runs, FINER) / top, 0.0, 1.0)[..., ::-1, :]  # the first row at the foot
    index = np.round(shade * (LEVELS - 1)).astype(np.uint8)
    side = index.shape[-1]
    ramp = np.round(255.0 * style.BARE_TO_GRASS(np.linspace(0.0, 1.0, LEVELS)))
    colors = np.vstack([ramp, np.zeros(4)]).astype(np.uint8)  # the gaps are clear
    sheet = np.full((index.shape[1], side, len(runs) * (side + GAP) - GAP), LEVELS, np.uint8)
    for i, run in enumerate(index):
        sheet[:, :, i * (side + GAP) : i * (side + GAP) + side] = run
    frames = [Image.fromarray(colors[frame]) for frame in sheet]
    shown = [FRAME_MS] * (len(frames) - 1) + [HOLD_MS]
    frames[0].save(
        path, save_all=True, append_images=frames[1:], duration=shown, loop=0, quality=80, method=4
    )
    frames[-1].save(still, quality=90, method=6)


def field_sites() -> str:
    """The field sites as GeoJSON, which GitHub shows as a map."""
    with DATA.open(encoding="latin-1", newline="") as file:
        rows = list(csv.DictReader(file))[1:]  # the first data row holds units
    places = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(row["Long"]), float(row["Lat"])]},
            "properties": {
                "place": f"{row['Location'].strip()}, {row['Country'].strip()}",
                "rainfall (mm a year)": float(row["MAP"]),
                "tree cover (%)": float(row["Woody_cover"]),
                "marker-color": style.TREES.mark,
                "marker-size": "small",
            },
        }
        for row in rows
    ]
    lines = ",\n".join(json.dumps(place, ensure_ascii=False) for place in places)
    return f'{{"type": "FeatureCollection", "features": [\n{lines}\n]}}\n'
