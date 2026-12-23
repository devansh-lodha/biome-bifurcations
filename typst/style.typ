// The shared look of the report and the slides: fonts, the locked palette, colored symbols, and
// the numbers the text quotes. Colors come only from assets/palette.toml (locked).

#let palette = toml("/assets/palette.toml")
#let role(name, shade) = rgb(palette.at(name).at(shade))
#let neutral(name) = rgb(palette.neutral.at(name))

#let text-font = "Lato"
#let math-font = "Lete Sans Math"
#let code-font = "JetBrains Mono"

// State variables in their meaning's ink, as in every figure.
#let O = text(fill: role("water", "ink"), $O$)
#let w = text(fill: role("water", "ink"), $w$)
#let d = text(fill: role("water", "ink"), $d$)
#let p = text(fill: role("water", "ink"), $p$)
#let G = text(fill: role("grass", "ink"), $G$)
#let T = text(fill: role("trees", "ink"), $T$)
#let F = text(fill: role("fire", "ink"), $F$)

// Everything the text quotes comes from the model and the data (`uv run biome numbers`).
#let build = sys.inputs.at("build", default: "/build")
#let numbers = json(build + "/numbers.json")
#let marks = numbers.landmarks
#let figure-file(medium, name) = build + "/figures/" + medium + "/" + name + ".pdf"

// A rainfall in mm/yr, rounded to 10 mm: the fitted rainfall scale is no more precise than that.
#let mm(x) = str(int(calc.round(x / 10) * 10))
// A whole number with its thousands marked by a comma.
#let grouped(n) = {
  let s = str(int(n))
  if s.len() > 3 { s.slice(0, s.len() - 3) + "," + s.slice(s.len() - 3) } else { s }
}
// A rainfall written out for reading.
#let rain(x) = grouped(int(mm(x)))
#let percent(x) = str(int(calc.round(x)))

// The numbers quoted most, under short names.
#let prm = numbers.parameters
#let alone = numbers.grass_alone
#let example = numbers.examples
#let experiment = numbers.experiment
#let switched(name) = numbers.mechanisms.find(row => row.mechanism == name).features
// Of ten drops landing on the ground, how many soak in, for a soaking number I.
#let soak(i) = 10 * i / (i + 1)
#let bare-soak = int(calc.round(soak(prm.eps)))
#let full-soak = int(calc.floor(soak(prm.eps + prm.beta)))
// The steps of the rain experiment, and the share of full cover given to a plant that has died
// out, as one part in this many.
#let rain-steps = experiment.steps_mm.map(x => str(int(x))).join([ to ])
#let seed-share = grouped(calc.round(1 / experiment.seed))
// The pattern experiment: how uneven its grass starts, in percent, and how long it runs.
#let unevenness = percent(example.maps_unevenness_percent)
#let map-time = grouped(example.maps_duration)
