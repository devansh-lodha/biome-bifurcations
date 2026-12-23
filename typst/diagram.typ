// The model as a picture. Water flows from rain down the middle to the plants on either side, and
// the plants act on each other, trees through shade and grass through fire.

#import "@preview/fletcher:0.5.8" as fletcher: diagram, edge, node
#import "style.typ": neutral, role

#let model-diagram(size: 9pt, tall: 1.0, wide: 1.0) = {
  set text(size: size, fill: neutral("label"))
  // Each store is a pill tinted by its meaning, like the names in the other pictures, its name a
  // size larger than the labels on the arrows.
  let store(pos, label, name) = node(
    pos,
    text(size: 1.2 * size, fill: role(name, "ink"), label),
    fill: role(name, "wash"),
    stroke: none,
    shape: fletcher.shapes.pill,
    inset: 0.5em,
  )
  // An arrow in the color of what it carries. Only what the picture does not already show is
  // named: that plants drink needs no label.
  let arrow(from, to, name, ..label) = edge(
    from,
    to,
    ..label,
    stroke: 1pt + role(name, "mark"),
    marks: "-|>",
  )
  let (surface, soil, deep) = ((1, 1), (1, 2.1), (2, 2.1))
  let (grass, trees, fire) = ((0, 3.4), (2, 3.4), (1, 4.5))
  // Spacing grows with the text; `tall` and `wide` reshape it for wide, low pages such as slides.
  diagram(
    spacing: (18mm * wide * (size / 9pt), 11mm * tall * (size / 9pt)),
    store((1, 0), [rain $p$], "water"),
    store(surface, [surface water $O$], "water"),
    store(soil, [soil water $w$], "water"),
    store(deep, [deep water $d$], "water"),
    store(grass, [grass $G$], "grass"),
    store(trees, [trees $T$], "trees"),
    store(fire, [fire $F$], "fire"),
    arrow((1, 0), surface, "water"),
    arrow(surface, (0, 1), "water", label: [lost], label-side: right, label-pos: 0.7),
    arrow(surface, soil, "water", label: [soaks in, faster under plants], label-side: left),
    arrow(
      soil,
      (0, 2.1),
      "water",
      label: [dries, slower in shade],
      label-side: right,
      label-pos: 0.6,
    ),
    arrow(soil, deep, "water", label: [trickles down], label-side: right, label-pos: 0.66),
    arrow(soil, grass, "water"),
    arrow(soil, trees, "water"),
    arrow(deep, trees, "water"),
    arrow(trees, grass, "trees", label: [shade], label-side: right),
    // Labels under a sloping arrow hang from the corner nearest to it, so the arrow clears them.
    arrow(grass, fire, "grass", label: [fuel], label-side: right, label-anchor: "north-east"),
    arrow(
      fire,
      trees,
      "fire",
      label: [kills young trees],
      label-side: right,
      label-anchor: "north-west",
    ),
  )
}
