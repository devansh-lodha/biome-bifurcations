// The pictures of the README and the card shown when the project is shared. Python draws the land
// and makes the dark versions; Typst adds the words, in the documents' fonts.

#import "style.typ": *
#import "pictures.typ": pill
#import "diagram.typ": model-diagram

#set page(width: auto, height: auto, margin: 0pt, fill: none)
#set text(font: text-font)
#show math.equation: set text(font: math-font)

#let picture = sys.inputs.picture
#let unit = 0.5pt // one unit of length of the drawn land
#let land(name) = image(build + "/figures/web/" + name + ".svg", width: 100%)

// The title as a picture, with a name for the rain and for each land.
#let hero = box(width: 1600 * unit, height: 696 * unit, {
  set text(size: 46 * unit)
  let named(x, y, body, name) = place(top + left, dx: x * unit, dy: y * unit, place(
    center + horizon,
    pill(body, name: name, size: 1em),
  ))
  place(top, land("land"))
  named(800, 36, [the same #rain(example.outcomes_rain_mm) mm of rain a year], "water")
  named(400, 654, [savanna, kept open by fire], "fire")
  named(1200, 654, [forest, kept closed by shade], "trees")
})

// What a link to the project shows: 1280 by 640 pixels, at 144 pixels per inch.
#let card = box(width: 640pt, height: 320pt, clip: true, fill: neutral("paper"), {
  place(bottom, dy: 7pt, land("land-dry"))
  place(top, pad(x: 40pt, top: 36pt, stack(
    spacing: 18pt,
    {
      set par(leading: 0.42em)
      text(size: 33pt, weight: "bold", fill: neutral("text"))[Why the same rain \ can grow grassland or forest]
    },
    text(size: 16pt, fill: neutral("label"))[A simple model of water, light, and fire #h(1fr) Devansh Lodha],
  )))
})

#if picture == "hero" { hero } else if picture == "card" { card } else if picture == "model" {
  model-diagram(size: 12pt, tall: 0.92, wide: 1.4)
} else { image(figure-file("slides", picture)) }
