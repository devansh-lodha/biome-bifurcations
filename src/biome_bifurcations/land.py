# Copyright (c) 2026 Devansh Lodha
# SPDX-License-Identifier: MIT

"""The land as a picture, drawn from a state of the model.

The README's picture, the share card, and the web page all draw the same shapes: trees with their
roots, blades of grass, flames, and raindrops. Every size follows from the model. Tree crowns
together cover the share of the ground that is the model's tree cover, grass stands as high as its
biomass, flames as high as fire spreads, and drops are as many as the rain brings. Only where a
tree stands and how its outline wobbles is drawn at random, from a fixed seed.

Shapes are SVG path data. The ground is at y = 0 and up is negative, as SVG counts it. All outlines
of a shape turn the same way round, so where they overlap they merge instead of leaving holes.
"""

from dataclasses import dataclass
from itertools import pairwise
from math import sqrt
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from collections.abc import Callable

    from biome_bifurcations.model import Array

type Point = tuple[float, float]
type Command = tuple[str, *tuple[float, ...]]

ROUND = 0.5523  # control distance of a quarter ellipse drawn as a cubic curve, over its radius
SOIL_DEPTH = 104.0  # how deep the drawn soil goes
THICK = 0.4  # grass biomass at which tufts are drawn; about what savanna holds
BLADE, GRASS_ROOT = 68.0, 24.0  # height of an average blade there, and depth of its roots
TUFT, BLADES = 24.0, 4  # width of a tuft, and blades in it
FLAME_HEIGHT = 88.0  # height of the tallest flame where fire spreads everywhere
FULL_ROOTS = 45.0  # half width of a crown from which on a tree's roots are full grown

# A flame of height 1 whose tip leans with the wind.
FLAME = (
    "M0 0C-.27 0-.29-.32-.14-.53C-.05-.66 .03-.8 .14-1C.14-.78 .31-.57 .28-.27C.26-.09 .15 0 0 0Z"
)


def path(*commands: Command) -> str:
    """SVG path data, its numbers as short as three decimals allow."""

    def short(number: float) -> str:
        text = f"{number:.3f}".rstrip("0").rstrip(".")
        return "0" if text == "-0" else text

    return "".join(letter + " ".join(map(short, numbers)) for letter, *numbers in commands)


def ellipse(center: Point, across: float, up: float, down: float) -> str:
    """An oval whose upper half is `up` high and whose lower half is `down` deep."""
    x, y = center
    return path(
        ("M", x - across, y),
        ("C", x - across, y - ROUND * up, x - ROUND * across, y - up, x, y - up),
        ("C", x + ROUND * across, y - up, x + across, y - ROUND * up, x + across, y),
        ("C", x + across, y + ROUND * down, x + ROUND * across, y + down, x, y + down),
        ("C", x - ROUND * across, y + down, x - across, y + ROUND * down, x - across, y),
        ("Z",),
    )


def limb(curve: tuple[Point, Point, Point, Point], thick: float, thin: float) -> str:
    """A trunk, branch, or root: a cubic curve that tapers from one thickness to another."""
    points = np.array(curve)
    along = points[[1, 2, 3, 3]] - points[[0, 0, 1, 2]]  # direction at each point
    aside = np.column_stack([-along[:, 1], along[:, 0]]) / np.linalg.norm(along, axis=1)[:, None]
    offset = aside * np.linspace(thick, thin, 4)[:, None] / 2.0
    one, other = (points - offset).tolist(), (points + offset).tolist()
    return path(
        ("M", *one[0]),
        ("C", *one[1], *one[2], *one[3]),
        ("L", *other[3]),
        ("C", *other[2], *other[1], *other[0]),
        ("Z",),
    )


def umbrella(rng: np.random.Generator) -> str:
    """A tree with room around it: a wide flat crown on forked limbs, as on the savanna.

    The unit of length is half the width of the crown, which spans from -1 to 1.
    """
    top, pads = -2.15, 6  # height of the crown, and how many tufts of leaves make it up
    fork = (0.03, 0.42 * top)
    shape = limb(((0.0, 0.02), (-0.03, 0.15 * top), (0.05, 0.3 * top), fork), 0.17, 0.12)
    for x, y in ((-0.62, top + 0.05), (-0.18, top), (0.3, top), (0.66, top + 0.05)):
        bends = (fork[0] + 0.12 * x, 0.6 * top), (0.62 * x, 0.72 * top)
        shape += limb((fork, *bends, (x, y)), 0.1, 0.045)
    for at in np.linspace(-1.0, 1.0, pads):
        across = 0.36 - 0.06 * abs(at) + rng.uniform(-0.02, 0.02)
        height = top - 0.17 * (1.0 - at**2) + rng.uniform(-0.03, 0.03)
        shape += ellipse((at * (1.0 - across), height), across, rng.uniform(0.17, 0.23), 0.11)
    return shape + ellipse((0.0, top - 0.06), 0.62, 0.16, 0.12)


def broadleaf(rng: np.random.Generator) -> str:
    """A tree in a crowd: a tall trunk under a deep crown, as in the forest.

    The unit of length is half the width of the crown, which spans close to -1 to 1.
    """
    middle, reach, tufts = -3.05, 1.22, 9  # of the crown: its height, half its depth, its tufts
    fork = (0.0, 0.52 * middle)
    shape = limb(((0.0, 0.02), (-0.02, 0.2 * middle), (0.02, 0.4 * middle), fork), 0.27, 0.18)
    for x, y in ((-0.42, 0.86 * middle), (0.05, 0.9 * middle), (0.46, 0.84 * middle)):
        bends = (0.05 * x, 0.62 * middle), (0.6 * x, 0.7 * middle)
        shape += limb((fork, *bends, (x, y)), 0.15, 0.08)
    turn = rng.uniform(0.0, 2.0 * np.pi)
    for i in range(tufts):
        angle = turn + 2.0 * np.pi * i / tufts + rng.uniform(-0.12, 0.12)
        size = rng.uniform(0.36, 0.5)
        narrow = 1.0 - 0.16 * max(0.0, np.sin(angle))  # an egg, slimmer toward the top
        center = narrow * (1.0 - size) * np.cos(angle), middle - (reach - size) * np.sin(angle)
        shape += ellipse(center, size, size, 0.9 * size)
    return shape + ellipse((0.0, middle), 0.7, 0.8, 0.7)


def tree_roots(rng: np.random.Generator) -> str:
    """The roots of a full-grown tree, which go far below the grass roots."""
    shape, reach = "", 52.0  # how far they spread to either side
    for side, depth in ((-1.0, 0.36), (-0.55, 0.7), (0.06, 0.92), (0.6, 0.66), (1.0, 0.33)):
        x = side * reach * rng.uniform(0.8, 1.15)
        y = depth * SOIL_DEPTH * rng.uniform(0.88, 1.06)
        main = (2.4 * side, -1.0), (0.12 * x, 0.5 * y), (0.62 * x, 0.62 * y), (x, y)
        shape += limb(main, 5.0, 1.3)
        if abs(side) > 0.5:  # noqa: PLR2004 (the taproot, nearly straight down, does not fork)
            fork = (0.5 * x, 0.55 * y), (0.62 * x, 0.72 * y), (0.7 * x, 0.95 * y)
            shape += limb((*fork, (0.72 * x, y + 11.0)), 2.2, 1.0)
    return shape


def tuft(rng: np.random.Generator) -> str:
    """A tuft of grass with its short roots, as it stands where grass biomass is THICK."""
    shape, half = "", 2.0  # half a blade's width at the ground
    for i in range(BLADES):
        x = (i - 0.5 * (BLADES - 1) + rng.uniform(-0.45, 0.45)) * TUFT / BLADES
        tall, lean = BLADE * rng.uniform(0.6, 1.12), BLADE * rng.uniform(-0.38, 0.5)
        up = (x - half + 0.1 * lean, -0.4 * tall), (x + 0.4 * lean, -0.8 * tall)
        down = (x + half + 0.4 * lean, -0.75 * tall), (x + half + 0.1 * lean, -0.35 * tall)
        shape += path(
            ("M", x - half, 1.0),
            ("C", *up[0], *up[1], x + lean, -tall),
            ("C", *down[0], *down[1], x + half, 1.0),
            ("Z",),
        )
    for side in (-1.0, 0.0, 1.0):
        x, deep = 0.33 * TUFT * side, GRASS_ROOT * rng.uniform(0.6, 1.1)
        end = x + rng.uniform(-4.0, 4.0), deep
        bends = (x, 0.3 * deep), (0.3 * x + 0.7 * end[0], 0.7 * deep)
        shape += limb(((x, 1.0), *bends, end), 1.8, 1.2)
    return shape


def raindrops(rng: np.random.Generator, count: int, width: float, height: float) -> Array:
    """Points scattered evenly over a stretch of sky, one row (x, y) per drop.

    Each new drop is the one of many tries that falls farthest from the drops before it, so the
    first few are as evenly spread as all of them. Distances wrap around the sides, which lets
    copies of the stretch stand side by side without a seam.
    """
    drops = np.array([[0.5 * width, 0.5 * height]])
    while len(drops) < count:
        tries = rng.uniform((0.0, 0.0), (width, height), (60, 2))
        gap = np.abs(tries[:, None] - drops[None])
        gap[..., 0] = np.minimum(gap[..., 0], width - gap[..., 0])
        nearest = np.hypot(gap[..., 0], gap[..., 1]).min(axis=1)
        drops = np.vstack([drops, tries[nearest.argmax()]])
    return drops


def rooted(x: float, across: float, up: float) -> str:
    """The transform that stands a shape at x, stretched sideways and upward."""
    return f"translate({x:.1f}) scale({across:.3f} {up:.3f})"


def grown(x: float, grass: float) -> str:
    """The transform of a tuft at x: as high as its grass biomass, and a little slimmer if low."""
    return rooted(x, sqrt(grass / THICK), grass / THICK)


@dataclass(frozen=True)
class Tree:
    """One tree of a stand: where it stands, and its shapes."""

    x: float
    share: float  # half the width of its crown, relative to the other trees of the stand
    crown: str  # trunk and crown, in units of half the crown's width
    roots: str
    wait: float = 0.0  # size the stand has reached before this tree starts to grow

    def half_width(self, size: float) -> float:
        """Half the width of its crown in a stand of the given size."""
        return max(0.0, size - self.wait) * self.share

    def standing(self, size: float) -> str:
        """The transform of its crown in a stand of the given size."""
        return rooted(self.x, self.half_width(size), self.half_width(size))

    def rooted(self, size: float) -> str:
        """The transform of its roots, which are full grown before the crown is."""
        full = min(1.0, self.half_width(size) / FULL_ROOTS)
        return rooted(self.x, full, full)


def stand(
    rng: np.random.Generator,
    places: list[Point],
    shape: Callable[[np.random.Generator], str],
    start: float = 0.0,
    wait: float = 0.0,
) -> list[Tree]:
    """Trees at the given places (x, share), counted from where their land starts.

    With a wait, they start to grow one after another, in random order, so that a land with few
    trees holds some grown ones and not many saplings.
    """
    turns = rng.permutation(len(places)).tolist()
    return [
        Tree(start + x, share, shape(rng), tree_roots(rng), wait * turn)
        for (x, share), turn in zip(places, turns, strict=True)
    ]


def between(
    rng: np.random.Generator, trees: list[Tree], shape: Callable[[np.random.Generator], str]
) -> list[Tree]:
    """A second row of trees, seen behind the gaps of the first and a little taller."""
    return [
        Tree(0.5 * (one.x + other.x), rng.uniform(1.12, 1.28), shape(rng), "")
        for one, other in pairwise(trees)
    ]


def scattered(rng: np.random.Generator, count: int, width: float, vary: float) -> list[Point]:
    """Places for a stand: evenly spaced but for a wobble, with sizes that vary by a share."""
    x = (np.arange(count) + 0.5 + rng.uniform(-0.14, 0.14, count)) * width / count
    return list(zip(x.tolist(), rng.uniform(1.0 - vary, 1.0 + vary, count).tolist(), strict=True))


def covered(trees: list[Tree], size: float, ends: Point) -> float:
    """Share of the ground between two ends that lies under at least one crown."""
    low, high = ends
    crowns = sorted(
        (tree.x - tree.half_width(size), tree.x + tree.half_width(size)) for tree in trees
    )
    total, reached = 0.0, low
    for left, right in crowns:
        total += max(0.0, min(right, high) - max(left, reached))
        reached = max(reached, min(right, high))
    return total / (high - low)


def crown_size(trees: list[Tree], cover: float, ends: Point) -> float:
    """The size at which a stand's crowns together cover the given share of the ground."""
    least = min(tree.share for tree in trees)
    low, high = 0.0, (ends[1] - ends[0]) / least + max(tree.wait for tree in trees)
    for _ in range(60):  # halve the interval until it is as narrow as float64 can tell
        middle = 0.5 * (low + high)
        low, high = (middle, high) if covered(trees, middle, ends) < cover else (low, middle)
    return low
