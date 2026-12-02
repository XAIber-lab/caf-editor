# Prompt RICOSTRUITI — Color Change e Generate (esperimento Gemini della tesi)

> ⚠ **RICOSTRUZIONE PLAUSIBILE, NON ORIGINALE.** I prompt esatti di colour/generate
> non furono salvati (conferma: commento in `AI evaluation manual/main.py`; in
> `dataset/*/prompt.txt` c'è solo il template DELETE). Wording ricavato da:
> foglio *CAF paradigm* (strategie/istruzioni per attività), stile dei template
> DELETE originali, system prompt `text.txt`. **Correggi a mano dove sbaglio** —
> ogni template ha la sua fonte citata. I DELETE in fondo sono gli ORIGINALI.
>
> Convenzione variabili (dai JSON di detection, come nei DELETE originali):
> `<ID>` id elemento/chart, `<N>` cardinalità, `<POS>` posizione, `<PALETTE>`
> lista colori HEX, `<MIN>–<MAX>` intervallo elementi da generare.

---

## PIE CHART

### Color Change *(fonte: CAF paradigm R4/R8/R12 — "firm command, number of slices, HTML codes, use as palette/theme")*

```
Generate a new image based on the original, applying the following modification:

Change the colour palette of the pie chart with id=<ID>. The chart contains <N> slices.
Apply the following colour theme to ALL the slices, using only these shades: <PALETTE>.

Do not generate new slices or elements.
Do not alter existing elements, their size, shape, border, or position.
Do not use hues outside the given palette.
Do not generate new text or numbers.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
Do not touch any part of the image outside the pie chart.
```

### Generate *(fonte: R5/R9/R13 — "interval of slices 2 to 5, allow layout rearrange, same colour scheme, no precise number")*

```
Generate a new image based on the original, applying the following modification:

Add new slices to the pie chart with id=<ID>, which originally contains <N> slices.
Add at least <MIN> and at most <MAX> new slices. You may rearrange the layout of the
chart in order to host the new slices, keeping the result coherent.

The new slices must match the existing visual style, in particular stick to the same
colour scheme of the chart.
Do not change the original layout of the image.
Do not edit anything outside the pie chart.
Do not generate new text or numbers.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
```

---

## BAR CHART

### Color Change *(fonte: R17/R21/R25 — "number of bars, palette to ALL bars, don't change size/text, only those shades")*

```
Generate a new image based on the original, applying the following modification:

Change the colour of the bars of the bar chart with id=<ID>. The chart contains <N> bars.
Apply the following colour theme to ALL the bars, using only these shades: <PALETTE>.

Do not generate new bars or elements.
Do not use colours outside the given palette.
Do not change the size of the chart or of the image itself.
Do not change the content of the text.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
Do not touch any part of the image outside the affected bars and chart.
```

### Generate *(fonte: R18/R22/R26 — "add at least 2 and at most 5 bars, only edit the bar chart, don't modify existing bars, no text/numbers, don't change orientation")*

```
Generate a new image based on the original, applying the following modification:

Add new bars to the bar chart with id=<ID>, which originally contains <N> bars.
Add at least <MIN> and at most <MAX> new bars, respecting the layout and proportions
of the existing chart.

Only edit the bar chart and its bars: do not modify the existing bars.
Do not change the orientation of the bars or of the chart.
Do not add any external visual elements.
Do not introduce numerical values or text.
Do not change the image size or background.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
```

---

## LINE CHART

### Color Change *(fonte: R30/R34 — "directly ask for the colour of the line; change line + keypoints + legend entry; don't touch grid/external; only palette shades")*

```
Applying the following modification and return the resulting image:

Change the colour of the line with id=<ID> to <COLOUR>. Change accordingly the colour
of its keypoints and of its legend entry, if present.

Do not change the colour of the grid or of external elements.
Do not use colours outside the <COLOUR> palette.
Do not create new lines or graphical elements.
Do not alter the position or shape of the line or of any other element.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
```

### Generate *(fonte: R31/R35 — "at least 1 at max 3 new lines, match the style, add legend entry for each new line, don't modify existing text/elements/size")*

```
Applying the following modification and return the resulting image:

Add new lines to the line chart with id=<ID>. Add at least <MIN> and at most <MAX>
new lines and make them coherent with the style of the existing chart.
If there is a legend, then for each new line add its entry to the legend.

Do not modify existing text.
Do not modify other existing elements.
Do not modify the size of the image.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
```

---

## SCATTER PLOT

### Color Change *(fonte: R43 sparse + Brief Evaluation R21 — "apply the specified colour to the scatter points, plot structure unchanged")*

```
Applying the following modification and return the resulting image:

Change the colour of the points of the scatter plot with id=<ID> to <COLOUR>.
The chart contains <N> points. Apply the colour to ALL the points.

Do not create any new points or graphical elements.
Do not alter the position, shape, or size of the points.
Do not touch axes, gridlines, labels, ticks, or any other parts of the chart layout.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
```

### Generate *(fonte: R44 — "bounded and scoped, constrain edits to data points only, don't alter chart size/labels; avoid 'match background'/'generate variations'")*

```
Applying the following modification and return the resulting image:

Add new points to the scatter plot with id=<ID>, which originally contains <N> points.
Add at least <MIN> and at most <MAX> new points, matching the visual style of the
existing points.

Constrain the edits to the data points only.
Do not alter the chart size, labels, or visual elements unrelated to data points.
Do not touch axes, gridlines, labels, ticks, or any other parts of the chart layout.
The output image must preserve the same resolution and aspect ratio as the original (600x600).
```

---

## DELETE — ORIGINALI (per riferimento, da `dataset/*/prompt.txt`)

Vedi file sorgente: `AI evaluation manual/dataset/{barchart,linechart,piechart,scatterplot}/prompt.txt`.
Sono gli unici prompt originali sopravvissuti; i ricostruiti sopra ne imitano registro e struttura.
