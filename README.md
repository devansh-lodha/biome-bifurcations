<h1 align="center">Why the same rain can grow grassland or forest</h1>

<p align="center">A simple model of water, light, and fire</p>

<p align="center">
  <a href="https://devansh-lodha.github.io/biome-bifurcations/"><b>Move the rain yourself</b></a> ·
  <a href="https://devansh-lodha.github.io/biome-bifurcations/report.pdf">Report</a> ·
  <a href="https://devansh-lodha.github.io/biome-bifurcations/slides.pdf">Slides</a>
</p>

<p align="center">
  <a href="https://devansh-lodha.github.io/biome-bifurcations/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/hero-dark.svg">
      <img src="docs/pictures/hero-light.svg" width="100%" alt="Two lands under the same 1,100 mm of rain a year. On the left a savanna, kept open by fire, with tall grass, a line of flames, and a few flat-topped trees. On the right a forest, kept closed by shade, with many trees over thin grass.">
    </picture>
  </a>
</p>

Two places can get the same rain year after year and still look nothing alike, one an open savanna and the other a closed forest. This project asks how that can be. It builds a model from a few physical facts about water, light, and fire, and solves it numerically. The model's answer is that between about 820 and 1,540 mm of rain a year the land can be either one, and its past decides which.

## The puzzle

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/spread-dark.svg">
    <img src="docs/pictures/spread-light.svg" width="640" alt="Tree cover against rainfall at 854 field sites. The highest cover rises with rain and levels off at 80 percent near 750 mm a year. Below that ceiling the sites are scattered all the way down to zero.">
  </picture>
</p>

Each point is one of 854 field sites in Africa. More rain allows more trees, up to a ceiling that levels off near 80 percent. Below the ceiling, rain says surprisingly little. Among the 47 sites that get about 800 mm a year, tree cover runs from nothing to 80 percent.

## What the model finds

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/sequence-dark.svg">
    <img src="docs/pictures/sequence-light.svg" width="640" alt="Tree cover in the model while rain rises and then falls. It passes from desert through open woodland, grassland, and savanna to forest. At the desert's edge and between savanna and forest, arrows mark jumps at different rains going up and coming down.">
  </picture>
</p>

Raise the rain slowly from desert to forest, then lower it again, and the land does not go back the way it came. Fire keeps savanna open. Thick grass carries fire, fire kills young trees, and with few trees to shade it the grass stays thick. Shade keeps forest closed. Under many trees the grass is too thin to burn, and without fire young trees fill every gap.

The desert's edge remembers too. Bare ground sheds most of its rain, so nothing grows until about 220 mm a year. Plants open the soil and let the rain in, so once they stand they last down to about 180 mm.

> [!TIP]
> On the [project's page](https://devansh-lodha.github.io/biome-bifurcations/) you can move the rain and watch the land settle. Take it past 1,540 mm a year and bring it back to 1,100. The savanna you started with is now a forest.

## Patterns at the desert's edge

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/pictures/patterns-still.webp">
    <img src="docs/pictures/patterns.webp" width="640" alt="Three squares of land seen from above. Even grass breaks up into spots on the left, a maze in the middle, and gaps on the right.">
  </picture>
</p>

With barely enough rain, plants do not grow evenly. Where grass is a little denser, more rain soaks in, and the bare ground around it sheds water toward it. Small differences grow into spots at 183 mm of rain a year, a maze at 190 mm, and gaps at 198 mm. Each square starts as even grass with 1 percent of random unevenness.

## The model

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/model-dark.svg">
    <img src="docs/pictures/model-light.svg" width="640" alt="How the model's parts act on each other. Rain becomes surface water, which soaks in faster under plants. Soil water feeds grass and trees, and some trickles down to deep water that only trees reach. Trees shade grass, grass fuels fire, and fire kills young trees.">
  </picture>
</p>

The model follows one patch of land under yearly rain $`p`$. Its surface water $`O`$, soil water $`w`$, grass $`G`$, and trees $`T`$ change as

$$\frac{dO}{dt} = p - I O - O$$

$$\frac{dw}{dt} = (1 - \theta) I O - L w - u w (G + T)$$

$$\frac{dG}{dt} = m_g \left[ w G \left( 1 - \frac{G}{L} \right) - G \right]$$

$$\frac{dT}{dt} = m_t \left[ (w + d) L (1 - h F) T - T \right]$$

Rain soaks in at rate $`I`$, a share $`L`$ of the light reaches the ground, deep water $`d`$ (which only trees reach) sits at its balance, and fire burns a share $`F`$ of the patch.

$$I = \varepsilon + \beta (G + T), \qquad L = e^{-kT}$$

$$d = \frac{\theta I O}{1 + u T}, \qquad F = \frac{G^n}{G^n + g_c^n}$$

Time is measured in drying times of bare soil. In the pattern experiment, every equation gains a spreading term, $`D_O \nabla^2 O`$ for surface water and $`\nabla^2 X`$ for the others. The code can also add grazing and browsing, which are zero in everything shown here. The [report](https://devansh-lodha.github.io/biome-bifurcations/report.pdf) gives each term its physical reason before using it, and [`model.py`](src/biome_bifurcations/model.py) explains every constant.

No jump is put in by hand, and every fact can be switched off to see what breaks without it. The field sites set a single number, the scale that turns the model's rain into millimeters.

## Where it goes wrong

Between about 360 and 580 mm a year the model's fire keeps out every tree, while almost every field site with that much rain has some. This is also its most fragile result. We halved each constant and then raised it by half, one at a time. Every feature survives in 18 of those 22 tests, and in each of the other four this treeless stretch is lost.

## Run it

```bash
git clone https://github.com/devansh-lodha/biome-bifurcations.git
cd biome-bifurcations
uv sync
uv run biome all
```

This computes every number, draws every figure, and builds the report, the slides, and the pictures on this page. It needs [uv](https://docs.astral.sh/uv/), [Typst](https://typst.app/open-source/), and LuaLaTeX (from TeX Live) with `fontspec` and `unicode-math`. A first run takes about 15 minutes on a laptop, and later runs redo only what has changed.

<details>
<summary>How the build works</summary>

`biome all` runs four stages in order.

- `numbers` writes every number the documents quote to `build/numbers.json`.
- `figures` draws each figure for the report and for the slides, in `build/figures/`.
- `documents` compiles `build/report.pdf` and `build/slides.pdf`.
- `web` makes the pictures of this README and the data of the web page, in `build/web/`. The published copies are in `docs/`.

A stage skips its work while the fingerprint stored in its artifact, a hash of the code, the data, and the stage's inputs, still matches, unless `--overwrite` is given. Costly simulations are kept in `cache/figures/` and rerun only when the model changes. Typst fetches its packages (`cetz` and `fletcher`) into `cache/typst/` on first use. `--build <dir>` and `--logs <dir>` choose other folders.

</details>

<details>
<summary>How it is checked</summary>

```bash
uv run ruff format --check
uv run ruff check
uv run ty check
uv run pytest
```

The tests cover the physics (water budget, exact derivatives, analytic thresholds, shade rule), the solver against brute-force simulation, the simulator against linear theory, the data file against its recorded checksum, how results respond when each constant is halved or raised by half, and the numbers quoted in the report, on this page, and on the project's page. Property tests draw their cases from a fixed seed, so every run is the same. GitHub ran the same checks on Linux, macOS, and Windows.

</details>

<details>
<summary>What is where</summary>

- `src/biome_bifurcations/model.py`: equations, parameters, exact derivatives
- `src/biome_bifurcations/steady.py`: exact steady states and their stability
- `src/biome_bifurcations/branches.py`: exact branches of steady states along rainfall
- `src/biome_bifurcations/settle.py`: the model run forward in time, to a steady state and along slowly changing rainfall
- `src/biome_bifurcations/patterns.py`: pattern test (growth of small ripples)
- `src/biome_bifurcations/simulate.py`: spatial simulation (semi-implicit spectral method)
- `src/biome_bifurcations/data.py`: field data and the tree-cover ceiling
- `src/biome_bifurcations/analysis.py`: regimes, their landmarks along rainfall, and the robustness check
- `src/biome_bifurcations/figures/`: one module per figure, in the shared style of `style.py`
- `src/biome_bifurcations/land.py`, `web.py`: the drawn land, and the pictures and data for the web
- `src/biome_bifurcations/cli.py`: pipeline stages
- `src/biome_bifurcations/parallel.py`: independent runs across all cores
- `tests/`: checks of physics, numerics, and results
- `report/`, `slides/`: the Typst report and talk, with their final PDFs
- `typst/`: the documents' shared style, the slide design, the diagrams, and the pictures' words
- `docs/`: the project's web page, with the pictures shown here
- `data/`: field data with provenance
- `assets/`: the fonts of all outputs, and the one palette that Python, Typst, and the web page share

</details>

## Data, license, and citation

The field data come from "Characteristics of African Savanna Biomes for Determining Woody Cover" (ORNL DAAC dataset 850), described in [`data/README.md`](data/README.md). GitHub can show the [sites on a map](docs/sites.geojson).

The code is under the [MIT license](LICENSE). The report, the slides, the web page, and their figures are under [CC BY 4.0](LICENSE-CC-BY). The fonts keep the [SIL Open Font License](assets/fonts/OFL.txt), and the data keep the terms of their source. To cite this work, use "Cite this repository" at the side of this page.

Devansh Lodha made this for EH-605, Modeling Earth System and Sustainability, at IIT Gandhinagar in Fall 2026.
