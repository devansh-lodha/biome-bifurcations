# Copyright (c) 2026 Devansh Lodha
# SPDX-License-Identifier: MIT

"""Figures and documents: print widths, the store for costly results, and the build stages."""

import shutil
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt
import numpy as np
import pytest

from biome_bifurcations import cli, model, style
from biome_bifurcations.figures import FIGURES, common, greening, maps

if TYPE_CHECKING:
    from pathlib import Path

    from matplotlib.figure import Figure


@pytest.fixture
def quick_runs(monkeypatch: pytest.MonkeyPatch, quick_trees: None) -> None:  # noqa: ARG001
    """Small stand-ins for the long runs, so drawing a figure needs no long simulation.

    The sweeps jump where the real ones do, so every arrow, window, and label gets drawn.
    """
    rng = np.random.default_rng(0)
    monkeypatch.setattr(maps, "_maps", lambda: rng.uniform(0.0, 0.15, (len(maps.RAINS), 8, 8)))
    rains = greening.RAINS
    jumps = [np.where(rains < r, 0.0, 0.2) for r in (290.0, 226.0)]  # with the loop
    smooth = [np.clip((rains - 290.0) / 2000.0, 0.0, None)] * 2  # without it, both ways
    grass = np.array(jumps + smooth)
    monkeypatch.setattr(greening, "sweeps", lambda: grass)


@pytest.mark.usefixtures("quick_runs")
@pytest.mark.parametrize("name", sorted(FIGURES))
def test_figure_draws_at_print_width(name: str) -> None:
    """Every figure is drawn exactly full or half the report's width."""
    style.use(style.REPORT)
    fig = FIGURES[name](style.REPORT)
    width = fig.get_size_inches()[0] / style.CM
    plt.close(fig)
    assert width == pytest.approx(style.REPORT.full) or width == pytest.approx(style.REPORT.half)


@pytest.mark.usefixtures("quick_runs")
@pytest.mark.parametrize("name", sorted(FIGURES))
def test_slide_figure_fits_its_slide(name: str) -> None:
    """Every slide figure is full or half the slide's width, and no taller than a slide allows."""
    style.use(style.SLIDES)
    fig = FIGURES[name](style.SLIDES)
    width, height = fig.get_size_inches() / style.CM
    plt.close(fig)
    assert width == pytest.approx(style.SLIDES.full) or width == pytest.approx(style.SLIDES.half)
    assert height <= style.MOST_ROOM * style.SLIDES.tallest + 1e-9


def test_jumps_are_found_between_settled_runs() -> None:
    """A jump is a large change between neighbors as visited, skipping runs that never settled."""
    rain = np.array([5.0, 4.0, 3.0, 2.0, 1.0])
    value = np.array([0.9, 0.8, np.nan, 0.1, 0.0])
    assert common.jumps((rain, value), 0.5) == [common.Jump(4.0, 2.0, 0.8, 0.1)]
    assert common.jumps((rain, value), 1.0) == []


def test_costly_results_are_computed_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The store computes a result the first time and reads it back after."""
    monkeypatch.setattr(common, "STORE", tmp_path)
    calls: list[int] = []

    def compute() -> np.ndarray:
        calls.append(1)
        return np.arange(3.0)

    first = common.stored("test", ("inputs",), compute, (model,))
    again = common.stored("test", ("inputs",), compute, (model,))
    assert calls == [1]
    assert np.array_equal(first, again)


def tiny(medium: style.Medium) -> Figure:
    """A minimal figure, to exercise the stage quickly."""
    fig, ax = plt.subplots(figsize=style.size(medium.half, 2.0))
    ax.plot([0.0, 1.0], [0.0, 1.0])
    return fig


@pytest.mark.skipif(shutil.which("lualatex") is None, reason="LuaLaTeX is not installed")
def test_stage_draws_each_medium_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The figures stage writes a report and a slides version, then skips while current."""
    monkeypatch.setattr(cli, "FIGURES", {"tiny": tiny})
    caplog.set_level("INFO")
    cli.stage_figures(tmp_path)
    assert (tmp_path / "figures" / "report" / "tiny.pdf").exists()
    assert (tmp_path / "figures" / "slides" / "tiny.pdf").exists()
    cli.stage_figures(tmp_path)
    assert "up to date" in caplog.text


def test_documents_compile_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The documents stage compiles the report and the slides, then skips while current."""
    compiled: list[str] = []

    def record(source: Path, *_: Path) -> None:
        compiled.append(source.stem)

    monkeypatch.setattr(cli, "_compile", record)
    (tmp_path / "numbers.json").write_text("{}", encoding="utf-8")
    caplog.set_level("INFO")
    cli.stage_documents(tmp_path)
    cli.stage_documents(tmp_path)
    assert compiled == ["report", "slides"]
    assert "up to date" in caplog.text
