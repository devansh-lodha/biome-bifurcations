# Copyright (c) 2026 Devansh Lodha
# SPDX-License-Identifier: MIT

"""The drawn land: crowns cover what the model says, and the outlines of a shape merge."""

import re
from typing import TYPE_CHECKING

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from biome_bifurcations import land

if TYPE_CHECKING:
    from collections.abc import Callable

    from biome_bifurcations.model import Array

ENDS = (0.0, 100.0)


def outlines(shape: str) -> list[Array]:
    """The closed outlines of a shape's path data, each as the corners of a fine polygon."""
    along = np.linspace(0.0, 1.0, 9)[1:, None]
    found = []
    for outline in shape.split("Z")[:-1]:
        corners = np.empty((0, 2))
        for letter, numbers in re.findall(r"([MCL])([^MCL]*)", outline):
            points = np.array(re.findall(r"-?(?:\d+\.?\d*|\.\d+)", numbers), dtype=np.float64)
            if letter != "C":
                corners = np.vstack([corners, points.reshape(-1, 2)])
                continue
            for one, other, end in points.reshape(-1, 3, 2):
                bend = (1.0 - along) ** 3 * corners[-1] + 3.0 * (1.0 - along) ** 2 * along * one
                bend += 3.0 * (1.0 - along) * along**2 * other + along**3 * end
                corners = np.vstack([corners, bend])
        found.append(corners)
    return found


def area(corners: Array) -> float:
    """Area inside a polygon. Its sign tells which way round the corners go."""
    x, y = corners.T
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


@pytest.mark.parametrize("draw", [land.umbrella, land.broadleaf, land.tree_roots, land.tuft])
def test_outlines_of_a_shape_turn_the_same_way(draw: Callable[[np.random.Generator], str]) -> None:
    """Where two outlines of a shape overlap they merge, since none turns against the others."""
    for seed in range(8):
        turns = {np.sign(area(each)) for each in outlines(draw(np.random.default_rng(seed)))}
        assert len(turns) == 1


def test_a_flame_is_one_outline_of_height_one() -> None:
    """A flame stands on the ground and is as high as the size it is given."""
    (corners,) = outlines(land.FLAME)
    assert corners[:, 1].min() == pytest.approx(-1.0)
    assert corners[:, 1].max() == pytest.approx(0.0, abs=1e-12)


@given(st.floats(0.01, 0.95), st.integers(0, 2**32 - 1))
def test_crowns_cover_the_share_they_should(cover: float, seed: int) -> None:
    """Crowns together cover the asked share of the ground, overlaps counted once."""
    rng = np.random.default_rng(seed)
    trees = land.stand(rng, land.scattered(rng, 6, ENDS[1], 0.2), land.umbrella, wait=2.0)
    size = land.crown_size(trees, cover, ENDS)
    assert land.covered(trees, size, ENDS) == pytest.approx(cover, abs=1e-9)
    ground = np.linspace(*ENDS, 4001)
    shaded = [np.abs(ground - tree.x) <= tree.half_width(size) for tree in trees]
    assert np.mean(np.any(shaded, axis=0)) == pytest.approx(cover, abs=5e-3)


def test_trees_start_to_grow_one_after_another() -> None:
    """A stand told to wait holds one tree at first, then two, then three."""
    rng = np.random.default_rng(0)
    trees = land.stand(rng, land.scattered(rng, 3, ENDS[1], 0.0), land.umbrella, wait=10.0)
    for size, standing in ((5.0, 1), (15.0, 2), (25.0, 3)):
        assert sum(tree.half_width(size) > 0.0 for tree in trees) == standing


def test_raindrops_fall_evenly() -> None:
    """No two drops crowd together, not even where two copies of the sky meet."""
    count, width, height = 60, 300.0, 100.0
    drops = land.raindrops(np.random.default_rng(0), count, width, height)
    sky = np.vstack([drops, drops + np.array([width, 0.0])])
    apart = np.linalg.norm(sky[:, None] - sky[None], axis=2)[~np.eye(2 * count, dtype=bool)]
    assert len(drops) == count
    assert apart.min() > 0.5 * np.sqrt(width * height / count)
