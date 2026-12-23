# Copyright (c) 2026 Devansh Lodha
# SPDX-License-Identifier: MIT

"""Shared test setup.

Hypothesis keeps its files in the project cache, and derives its examples from a fixed seed per
test, so every run checks the same cases and any failure reproduces exactly.
"""

from pathlib import Path

import numpy as np
import pytest
from hypothesis import configuration, settings

from biome_bifurcations.analysis import rainfall_scale
from biome_bifurcations.cli import DATA
from biome_bifurcations.figures import greening, maps, sequence
from biome_bifurcations.model import Params

configuration.set_hypothesis_home_dir(Path(__file__).parents[1] / "cache" / "hypothesis")
settings.register_profile("repo", derandomize=True, deadline=None)
settings.load_profile("repo")


@pytest.fixture(scope="session")
def scale() -> float:
    """Rainfall scale that the data set (mm/yr per model unit)."""
    return rainfall_scale(Params(), DATA)


@pytest.fixture
def quick_trees(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stand-in for the long rainfall sweeps, jumping at the rainfalls where the real ones do.

    Plants appear at the desert edge, fire clears the trees, and savanna and forest swap far above.
    """
    # Corners of each sweep: rainfall, then tree cover (percent) and grass there, with straight
    # lines between, steep only at jumps.
    rising = (
        [50, 222, 223, 327, 330, 360, 575, 700, 1535, 1536, 2500],
        [0, 0, 30, 44, 45, 0, 0, 20, 60, 90, 92],
        [0, 0, 0.1, 0.1, 0.4, 0.4, 0.4, 0.4, 0.4, 0.1, 0.1],
    )
    falling = (
        [50, 180, 181, 327, 330, 360, 575, 700, 815, 816, 2500],
        [0, 0, 28, 44, 45, 0, 0, 20, 40, 78, 92],
        [0, 0, 0.1, 0.1, 0.4, 0.4, 0.4, 0.4, 0.4, 0.1, 0.1],
    )
    states = np.ones((2, len(sequence.RAINS), 4))  # its water is never drawn
    for sweep, (rain, trees, grass) in zip(states, (rising, falling), strict=True):
        shade = np.interp(sequence.RAINS, rain, trees) / 100.0
        sweep[:, 2] = np.interp(sequence.RAINS, rain, grass)
        sweep[:, 3] = -np.log1p(-shade) / Params().k  # the trees that cast it
    monkeypatch.setattr(sequence, "states", lambda: states)


@pytest.fixture
def quick_runs(monkeypatch: pytest.MonkeyPatch, quick_trees: None) -> None:  # noqa: ARG001
    """Small stand-ins for the long runs, so drawing a figure needs no long simulation.

    The sweeps jump where the real ones do, so every arrow, window, and label gets drawn.
    """
    grown = np.random.default_rng(0).uniform(0.0, 0.15, (len(maps.RAINS), 2, 8, 8))
    monkeypatch.setattr(maps, "film", lambda: grown)
    rains = greening.RAINS
    jumps = [np.where(rains < r, 0.0, 0.2) for r in (290.0, 226.0)]  # with the loop
    smooth = [np.clip((rains - 290.0) / 2000.0, 0.0, None)] * 2  # without it, both ways
    grass = np.array(jumps + smooth)
    monkeypatch.setattr(greening, "sweeps", lambda: grass)
