# Plot plan

```json
{
  "columns": 2, "width_mm": 180, "height_mm": 86, "dpi": 300,
  "style": {"grid":false, "line_pt":1.5, "font_pt":9},
  "panels": [
    {"kind":"line","title":"Time course","x":"Hour","y":["A","B"],"xlabel":"Hour","ylabel":"Temperature (°C)","errors":{"A":"SE_A","B":"SE_B"}},
    {"kind":"bar","title":"Uncertainty","x":"Hour","y":["SE_A","SE_B"],"labels":{"SE_A":"A","SE_B":"B"},"ylabel":"Standard error (°C)"}
  ]
}
```

- Use UTF-8 CSV/TSV or an XLSX worksheet with one header row. Provide one column per series and comparable units per axis. Missing selected values, Excel formulas, duplicate headers, unrecognized types or inconsistent rows stop plotting. If the source needs reshaping or filtering, preserve it and document the independent transformation and exclusions. No imputation or hidden aggregation.
- line and scatter use numeric x and y. Lines follow file order. bar uses category x and numeric y. Errors map each series to a nonnegative magnitude column in the same units. Labels sharing a displayed name share color across panels. Per-panel colors maps column names to hex colors. Use legend_loc, marker (line), rotation, xlabel, ylabel and title as appropriate. For positive line/scatter/box values, yscale may be log.
- box uses the raw y columns, one box per series using Matplotlib defaults. histogram shares edges across y series within each panel, with bins as an integer. heatmap maps each row to an observation and y columns to numeric features, optionally x to row labels; scale_label names the colorbar. Supply heat_colors for a custom gradient.
- Up to 16 panels. Style keys include palette (array of RGB hex strings), background, ink, font, font_pt, line_pt, axis_pt, box, grid and heat_colors. Inferred colors are ordered by frequency and can include antialias shades. Override them to match the reference legend and ensure contrasts. The palette defaults to a fallback for monochrome sources. PDF font candidates describe the entire page. Single-color plots and non-Latin labels deserve a visual check.
- Reproduction uses the output folder with its adjacent data.json, plot.json and reproduce.py. Install requirements.txt in a fresh environment using the Python version in check.json. Re-run into an unused directory. Fonts and rendering libraries may differ across platforms. SVG text remains text; PDF embeds supported fonts.
