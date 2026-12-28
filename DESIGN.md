---
name: Raavi
description: A Nastaliq practice board where a broken line is mended by hand.
colors:
  clay: "#cdd6b0"
  clay-light: "#e6ebcf"
  clay-deep: "#b6c193"
  ink: "#1d1b38"
  ink-soft: "#423f5c"
  vermilion: "#c22f2f"
  vermilion-bright: "#ff7a63"
  on-vermilion: "#ffffff"
  soft-on-ink: "#b9bdb4"
  soft-on-vermilion: "#ffe9e2"
  unmended: "#62635a"
typography:
  display:
    fontFamily: "Nastaliq, serif"
    fontSize: "clamp(2.35rem, min(7.45vw, 11.5vh), 7.6rem)"
    fontWeight: 700
    lineHeight: 1.95
  headline:
    fontFamily: "Mukta, sans-serif"
    fontSize: "clamp(2.3rem, 5.2vw, 4.4rem)"
    fontWeight: 800
    lineHeight: 1.02
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Mukta, sans-serif"
    fontSize: "clamp(1.7rem, 3.3vw, 2.7rem)"
    fontWeight: 800
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  body:
    fontFamily: "Mukta, sans-serif"
    fontSize: "1.19rem"
    fontWeight: 500
    lineHeight: 1.55
  label:
    fontFamily: "Mukta, sans-serif"
    fontSize: "1.3rem"
    fontWeight: 800
    lineHeight: 1.55
rounded:
  control: "6px"
spacing:
  edge: "clamp(1.25rem, 4vw, 3.5rem)"
  section: "clamp(5rem, 11vw, 9rem)"
  column-gap: "clamp(2rem, 5vw, 5rem)"
components:
  button-primary:
    backgroundColor: "{colors.vermilion}"
    textColor: "{colors.on-vermilion}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "0.5rem 1.5rem"
  button-primary-hover:
    backgroundColor: "{colors.ink}"
  button-primary-on-vermilion:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.clay-light}"
  button-primary-on-vermilion-hover:
    backgroundColor: "{colors.clay-light}"
    textColor: "{colors.ink}"
  button-play:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.clay-light}"
    rounded: "{rounded.control}"
    padding: "0.3rem 1.2rem"
  button-play-hover:
    backgroundColor: "{colors.vermilion}"
    textColor: "{colors.on-vermilion}"
  button-star:
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0.3rem 1rem"
  button-star-hover:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.clay-light}"
  script-sheet:
    backgroundColor: "{colors.clay-light}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "1.4rem 1.5rem"
---

# Design System: Raavi

## Overview

**Creative North Star: "The Practice Board"**

Calligraphers measure each letter in rhombic dots. Raavi measures each spoken word the same way. The site is a clay-washed practice board: indigo ink, one vermilion, very large Nastaliq, and a dot that always stands for something, usually a moment of real speech.

The pages are flat and open. Whole fields of colour separate the parts, not cards. Motion has two gestures: dots land and turn, and ink is wiped in from the right.

This file covers the public website in `docs/`. The app in `frontend/` uses stock Mantine with a teal accent and is not covered.

**Key Characteristics:**
- Real Urdu, Hindi and English text is the main image.
- The rhombic dot is the only ornament, and also the control, the marker and the chart.
- Full-width fields of clay, indigo and vermilion.
- No shadows and no gradients as decoration.

## Colors

A pale green clay, a violet-leaning indigo and one hot red.

### Primary
- **Measuring Vermilion** (`vermilion`): the primary action, mended or active dots, short values worth noticing, and one whole field. As small text it sits on Washed Clay only (4.6:1); on Board Clay (3.7:1) it is for dots, lines and grounds.
- **Lit Vermilion** (`vermilion-bright`): takes vermilion's place on indigo, where the darker red is too dim.

### Neutral
- **Board Clay** (`clay`): the page ground, and resting dots on indigo.
- **Washed Clay** (`clay-light`): a lighter section, the script sheet, selected controls, and text on indigo.
- **Damp Clay** (`clay-deep`): dividing rules and quiet hovers on clay.
- **Reed-Pen Indigo** (`ink`): text, play controls, the indigo field and the footer.
- **Thinned Ink** (`ink-soft`): secondary text on clay. Use `soft-on-ink` and `soft-on-vermilion` on the other fields.
- **Unmended Grey** (`unmended`): scattered letters and dots that the pen has not reached.

### Named Rules
**The Field Rule.** Each section sets its ground, text, soft text and dot colour together. Never carry one field's soft text or dot onto another.

**The Red Means Reached Rule.** In anything that plays or fills, vermilion marks what has been spoken, mended or switched on. What is still to come stays grey, ink or clay.

## Typography

**Display Font:** Nastaliq (with serif)
**Body Font:** Mukta (with sans-serif)

**Character:** Nastaliq supplies the drama. Mukta is sturdy and plain, and draws Devanagari and Latin in one hand, so mixed lines hold together. Both are self-hosted; Mukta comes in 500 and 800 only.

### Hierarchy
- **Display** (700, line-height 1.95 or more): Urdu lines used as the picture. The same line in Hindi is Mukta 800 at line-height 1.6. The closing name grows to `min(33vw, 30rem)`.
- **Headline** (800, line-height 1.02): section headings, balanced. The opening claim is slightly larger, up to 4.7rem.
- **Title** (800, line-height 1.15): setup steps.
- **Body** (500, line-height 1.55): prose, held to 34 to 40rem wide.
- **Label** (800): actions. Smaller controls use the same weight at body size.

### Named Rules
**The Room For Nastaliq Rule.** Urdu text gets a line-height of at least 1.9. Its strokes fall far below the line and are cut off by Latin spacing.

**The Mixed Line Rule.** Mark every word's language. English inside a large Urdu line is Mukta 800 at about 0.8em, so both scripts look the same size.

Times, counts and durations use tabular figures.

## Layout

Content runs the full width between fluid page edges (`edge`); there is no centred container. Sections are separated by `section` space. Headings and their explanation sit in two uneven columns (1.25fr to 1fr), aligned at the bottom. Rows span the full width.

At 860px and below, columns become one, the page links leave the header, table rows restack, and the pen rail moves above its buttons. Wide screens under 800px high get a smaller hero line, so the claim still fits.

Urdu runs right to left, and its controls do too: the pen starts at the right for Urdu and at the left for Hindi.

## Elevation & Depth

Flat. There are no shadows. Depth comes from fields of colour and from Washed Clay on Board Clay. The sticky header is plain clay.

## Shapes

Two shapes only: gently rounded rectangles (6px) for controls and sheets, and squares turned 45 degrees. Outlined dots have 2px to 4px corners; filled ones are sharp.

A row of dots in the field's own colour runs along the top of each indigo or vermilion section, just above its edge. Rules between rows are 1px on indigo and 2px on clay.

### Named Rules
**The Dot Counts Rule.** A dot carries meaning: a length of speech, a level, a state, a position or an action. The field edge and the closing row are the only purely ornamental uses.

## Components

Controls are plain and solid at rest; the dot does the moving. The shared easing is `cubic-bezier(.16, 1, .3, 1)`, over 0.3 to 0.8 seconds. Reduced motion removes animation, delays and the opening sweep. Keyboard focus is a 3px outline in the field's text colour, offset 4px.

### Buttons
- **Primary:** vermilion, at least 3.5rem high, led by a small white dot. On hover the ground turns indigo and the dot makes a half turn and grows. On the vermilion field it is indigo, and turns Washed Clay on hover.
- **Play:** indigo with a play or pause icon, at least 3rem high. It turns vermilion on hover, and its label changes with its state.
- **Star:** a 2px outline that fills with indigo on hover while the star turns. The count appears only when there is one.
- **Pressed:** primary and star shrink to 97%.

### Script Switch
Two borderless buttons, each in its own script. The selected one sits on Washed Clay; hover uses Damp Clay.

### Navigation
A sticky clay bar with the name in both scripts, plain text links and the star button. A 3px vermilion line grows under a link from the left.

### The Pen
The signature. A vermilion dot with a pale edge runs along a rail of dots, grouped by word; each dot is about 0.12 seconds of speech. As it moves, scattered grey letters are wiped into joined words, and their dots straighten and turn red. It follows the hand, the keyboard or the playing voice.

### Speech Rows
Each mood is a full-width row button: icon, name, a row of dots sized by loudness, and the duration. The row's width shows its length. Dots light as the voice passes.

### Tracks
Three loudness charts drawn in dots, crossed by one 3px playhead. A dot switch mutes each track, and a muted chart fades to 25%.

### Ticks and Questions
Setup ticks are large outlined dots that make a half turn and fill when done. Questions are ruled rows with an outlined dot that turns and fills when open.

## Do's and Don'ts

### Do:
- **Do** let real text in its own script be the picture.
- **Do** tie dots to real timing or loudness data where they show speech.
- **Do** change ground, text, soft text and dot colour together on a new field.
- **Do** turn dots in quarter or half turns, so they always come to rest as a rhombus.
- **Do** show the words of every recording on the page, and start sound only when asked.

### Don't:
- **Don't** set Nastaliq with Latin line-height.
- **Don't** put a vermilion button on the vermilion field, or Measuring Vermilion on indigo.
- **Don't** add shadows, or a second accent colour.
- **Don't** use circles or rounded bars for markers, sliders or sound levels. Use the dot.
- **Don't** use pictures of musical instruments or notes. Raavi has none in its sound.
