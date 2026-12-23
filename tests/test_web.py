# Copyright (c) 2026 Devansh Lodha
# SPDX-License-Identifier: MIT

"""The README and the web page: their pictures, their data, and the numbers they quote."""

import base64
import collections
import itertools
import json
import re
import tomllib
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from biome_bifurcations import cli, style, web
from biome_bifurcations.analysis import features
from biome_bifurcations.data import DATA, load_sites
from biome_bifurcations.figures import maps, outcomes, sequence, spread
from biome_bifurcations.model import Params

if TYPE_CHECKING:
    from pathlib import Path

DOCS = cli.ROOT / "docs"
SITE = "https://devansh-lodha.github.io/biome-bifurcations/"
README = (cli.ROOT / "README.md").read_text(encoding="utf-8")
PAGE = (DOCS / "index.html").read_text(encoding="utf-8").replace("&nbsp;", " ")
PICTURES = sorted((DOCS / "pictures").glob("*-light.svg"))
# Both sides (mm/yr) of every edge between two lands: enough to find where each edge lies.
EDGES = np.array([180, 181, 223, 224, 356, 357, 575, 576, 815, 816, 1535, 1536], dtype=np.float64)


def mm(rain: float) -> str:
    """A rainfall as the documents write it, to the nearest 10 mm."""
    return f"{10 * int(rain / 10.0 + 0.5):,}"


def tags(picture: str) -> collections.Counter[str]:
    """How often each kind of element occurs in an SVG."""
    root = ET.fromstring(picture)  # noqa: S314 (made here)
    return collections.Counter(each.tag.rpartition("}")[2] for each in root.iter())


@pytest.mark.usefixtures("quick_trees")
def test_dark_pictures_keep_to_the_palette() -> None:
    """Going dark trades colors only within the palette, and doing it twice changes nothing."""
    palette = tomllib.loads((style.ASSETS / "palette.toml").read_text(encoding="utf-8"))
    day = web.scene()
    dark = web.night(day)
    assert dark != day
    assert web.night(dark) == day
    colors = {color for shades in palette.values() for color in shades.values()}
    assert set(re.findall(r"#[0-9a-f]{6}", day + dark)) <= colors


@pytest.mark.usefixtures("quick_trees")
def test_only_the_rain_is_left_out_of_a_dry_scene() -> None:
    """The share card's land is the README's, without its rain."""
    assert style.WATER.mark in web.scene()
    assert style.WATER.mark not in web.scene(rain=False)


def test_flattening_unpacks_pictures_and_keeps_an_outline_once() -> None:
    """An embedded picture becomes outlines, white goes, and a repeated outline is written once."""
    often = '<path fill="#123456" d="M1 2.34567L3 4Z"/>' * web.OFTEN
    inner = f'<svg xmlns="{web.SVG}"><path fill="#ffffff" d="M0 0L9 9Z"/>{often}</svg>'
    packed = base64.b64encode(inner.encode()).decode()
    picture = web.flat(
        f'<svg xmlns="{web.SVG}" xmlns:xlink="{web.XLINK}"><image width="2" height="3" '
        f'xlink:href="data:image/svg+xml;base64,{packed}"/></svg>'
    )
    found = tags(picture)
    assert (found["image"], found["use"], found["path"]) == (0, web.OFTEN, 1)
    assert "2.346" in picture
    assert "2.34567" not in picture


@pytest.mark.parametrize("path", PICTURES, ids=lambda path: path.stem)
def test_published_pictures_stand_alone(path: Path) -> None:
    """Each picture embeds none, names nothing twice, and has a dark version of its own."""
    light = path.read_text(encoding="utf-8")
    dark = path.with_name(path.name.replace("light", "dark"))
    assert dark.read_text(encoding="utf-8") == web.night(light)
    assert tags(light)["image"] == 0
    names = re.findall(r'\bid="([^"]+)"', light)
    assert len(names) == len(set(names))
    assert set(re.findall(r'href="#([^"]+)"', light)) <= set(names)


@pytest.mark.usefixtures("quick_trees")
def test_page_data_follow_the_sweeps(monkeypatch: pytest.MonkeyPatch) -> None:
    """The page holds both sweeps, names each land, and fills a run that never settled."""
    states = sequence.states().copy()
    states[0, 100] = np.nan
    monkeypatch.setattr(sequence, "states", lambda: states)
    page = json.loads(web.page_land())
    up, down = sequence.sweeps()[:, : web.SHOWN]
    up[100] = up[99]
    assert page["rising"]["cover"] == pytest.approx(up, abs=0.01)
    assert page["falling"]["cover"] == pytest.approx(down, abs=0.01)
    # Where grass first carries fire, some trees still stand, so savanna comes twice.
    lands = ["desert", "open woodland", "savanna", "grassland", "savanna", "forest"]
    for sweep in ("rising", "falling"):
        assert [name for name, _ in itertools.groupby(page[sweep]["name"])] == lands
    assert page["windows"] == [[180.0, 222.0], [814.0, 1534.0]]


@pytest.mark.usefixtures("quick_trees")
def test_page_forest_stays_inside_its_picture() -> None:
    """No crown of the forest is cut off by the picture's sides, at any rainfall."""
    page = json.loads(web.page_land())
    names, crowns = page["rising"]["name"], page["rising"]["crowns"]
    size = max(crown for name, crown in zip(names, crowns, strict=True) if name == "forest")
    for tree in page["land"]["forest"]:
        assert size * tree["share"] <= tree["x"] <= web.PAGE - size * tree["share"]


def test_finer_maps_pass_through_the_coarse_ones() -> None:
    """Sampling a map more finely keeps every value it had, and adds what its waves imply."""
    x = 2.0 * np.pi * np.arange(8) / 8
    fine = 2.0 * np.pi * np.arange(24) / 24
    coarse = 1.0 + np.cos(x)[:, None] * np.sin(2.0 * x)[None, :]
    assert web.finer(coarse, 3) == pytest.approx(
        1.0 + np.cos(fine)[:, None] * np.sin(2.0 * fine)[None, :]
    )


def test_film_ends_on_its_still(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The film shows every frame of all three maps side by side, with clear gaps, forever."""
    runs = np.random.default_rng(0).uniform(0.1, 1.0, (len(maps.RAINS), 4, 8, 8))
    monkeypatch.setattr(maps, "film", lambda: runs)
    web.film(tmp_path / "film.webp", tmp_path / "still.webp")
    with Image.open(tmp_path / "film.webp") as film, Image.open(tmp_path / "still.webp") as still:
        side = 8 * web.FINER
        assert film.size == still.size == (3 * side + 2 * web.GAP, side)
        assert (getattr(film, "n_frames", 1), film.info["loop"]) == (4, 0)
        film.seek(3)
        last, end = (np.asarray(each.convert("RGBA"), dtype=float) for each in (film, still))
        assert np.all(last[:, side : side + web.GAP, 3] == 0.0)
        assert np.abs(last - end)[:, :side].mean() < 12.0  # both are compressed a little


def test_sites_lie_in_africa() -> None:
    """The map holds every field site, at a place in Africa."""
    sites = json.loads(web.field_sites())["features"]
    places = np.array([site["geometry"]["coordinates"] for site in sites])
    assert len(sites) == len(load_sites(DATA).rain)
    assert np.all((places > (-18.0, -35.0)) & (places < (52.0, 38.0)))


def test_published_files_are_current() -> None:
    """The page's colors, its icon, and the map of sites are what the code makes now."""
    made = {
        "palette.css": web.palette_css(),
        "icon.svg": web.icon(),
        "sites.geojson": web.field_sites(),
    }
    for name, text in made.items():
        assert (DOCS / name).read_text(encoding="utf-8") == text, name
    for name in ("report", "slides"):
        original = cli.ROOT / name / f"{name}.pdf"
        assert (DOCS / f"{name}.pdf").read_bytes() == original.read_bytes(), name


def test_words_quote_the_model(scale: float) -> None:
    """The rainfalls in the README and on the page are the model's, and the counts the data's."""
    found = features(Params(), scale, EDGES)
    bare, greens = found["desert tipping"]
    treeless = found["grassland"]
    savanna, forest = found["savanna-forest tipping"]
    rain = load_sites(DATA).rain
    near = np.sum(np.abs(rain - spread.SPREAD_MM) <= spread.WINDOW_MM)
    spots, maze, gaps = (f"{each:.0f} mm" for each in maps.RAINS)
    quotes = (
        f"between about {mm(savanna)} and {mm(forest)} mm of rain a year",
        f"nothing grows until about {mm(greens)} mm a year",
        f"they last down to about {mm(bare)} mm",
        f"past {mm(forest)} mm a year and bring it back to {mm(outcomes.RAIN_MM)}",
        f"Between about {mm(treeless[0])} and {mm(treeless[1])} mm a year",
        f"{len(rain)} field sites",
        f"the {near} sites that get about {mm(spread.SPREAD_MM)} mm a year",
        f"spots at {spots} of rain a year, a maze at {maze}, and gaps at {gaps}",
        f"{100.0 * maps.NOISE:.0f} percent of random unevenness",
    )
    for quote in quotes:
        assert quote in README, quote
    quotes = (
        f"past {mm(forest)} mm a year, then bring it back to {mm(outcomes.RAIN_MM)}",
        f"between {mm(savanna)} and {mm(forest)} mm a year",
        f"until about {mm(greens)} mm a year",
        f"they last down to about {mm(bare)}.",
    )
    for quote in quotes:
        assert quote in PAGE, quote


def test_links_lead_somewhere() -> None:
    """Every link of the README and the page to a file of this project finds it."""
    links = re.findall(r'(?:href|src|srcset|content)="([^"]+)"', README + PAGE)
    links += re.findall(r"\]\(([^)]+)\)", README)
    ours = [link.removeprefix(SITE) for link in links if link.startswith(SITE)]
    assert ours
    assert all((DOCS / (link or "index.html")).exists() for link in ours)
    here = re.findall(r'(?:src|srcset)="(docs/[^"]+)"|\]\(((?!http)[^)#]+)\)', README)
    assert here
    assert all((cli.ROOT / (one or other)).exists() for one, other in here)
    page = re.findall(r'(?:href|src)="((?!http)[^"#]+)"', PAGE)
    assert page
    assert all((DOCS / link).exists() for link in page)


@pytest.mark.usefixtures("quick_runs")
def test_web_stage_makes_everything_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The web stage makes each generated file that docs/ publishes, then skips while current."""

    def draw(source: Path, target: Path, *_: object) -> None:
        assert source.name == "web.typ"
        target.write_text(f'<svg xmlns="{web.SVG}"/>', encoding="utf-8")

    monkeypatch.setattr(cli, "_compile", draw)
    (tmp_path / "numbers.json").write_text("{}", encoding="utf-8")
    slides = tmp_path / "figures" / "slides"
    slides.mkdir(parents=True)
    for name in web.FIGURES:
        (slides / f"{name}.pdf").write_bytes(b"")
    caplog.set_level("INFO")
    cli.stage_web(tmp_path)
    folder = tmp_path / "web"
    made = {path.relative_to(folder) for path in folder.rglob("*") if path.is_file()}
    kept = {path.relative_to(DOCS) for path in DOCS.rglob("*") if path.is_file()}
    assert made <= kept
    assert {path for path in kept if path.parent.name == "pictures"} <= made
    assert "up to date" not in caplog.text
    cli.stage_web(tmp_path)
    assert "up to date" in caplog.text
