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
from biome_bifurcations.figures import sequence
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
    """A stand-in for the long tree-cover sweeps, jumping at the rainfalls where the real ones do.

    Trees appear at the desert edge, fire clears them, and savanna and forest swap far above.
    """
    # Tree cover (percent) at corners of each sweep; straight lines between, steep only at jumps.
    rising = (
        [50, 222, 223, 330, 360, 575, 700, 1535, 1536, 2500],
        [0, 0, 30, 45, 0, 0, 20, 60, 90, 92],
    )
    falling = (
        [50, 180, 181, 330, 360, 575, 700, 815, 816, 2500],
        [0, 0, 28, 45, 0, 0, 20, 40, 78, 92],
    )
    trees = np.array([np.interp(sequence.RAINS, *corners) for corners in (rising, falling)])
    monkeypatch.setattr(sequence, "sweeps", lambda: trees)
