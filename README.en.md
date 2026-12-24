<p align="center"><img src="assets/taionis-logo.png" alt="Taionis 太元" width="100"></p>
<h1 align="center">Taionis Figure</h1>
<p align="center"><b>Learn a figure’s visual style and plot your own measurements with reproducible Python code.</b></p>
<p align="center"><a href="README.md">中文</a> · <b>English</b></p>

![Taionis Figure · Local comparison](docs/review.png)

## Install

Extract the [ZIP](https://github.com/RongpengGong/Taionis-Figure/archive/refs/heads/main.zip) or clone this repository. Open a terminal in the project directory with Python 3.9 or later.

| Platform | Install for Codex |
|---|---|
| macOS | `python3 install.py` |
| Windows | `py -3 install.py` |

For Claude Code or DeepSeek Harness append `claude` or `dsh` after install.py. The installer creates a separate skill environment that can reuse available Python packages. It stops if the skill already exists. Start a new agent chat after installation.

> Use $taionis-figure to match the attached figure’s style using my Excel measurements. Use the supplied SE columns and deliver vector figures and a Python reproduction bundle.

## Workflow and limitations

A reference image or PDF supplies a candidate palette, aspect ratio and axis hints. The agent checks legend order, chart type and labels. Measurements come only from the user's CSV, TSV or XLSX file. Raster font settings are estimates. Verify units and error definitions before plotting.

Choose line, scatter, grouped bar, box, histogram or heatmap panels. The renderer rejects missing selected values, Excel formulas and negative error magnitudes. It writes PDF, SVG with live text and PNG along with a Python script, a snapshot of the selected columns, the plot specification and dependency versions. The heatmap matrix is a raster layer. The example uses simulated temperatures and standard errors. Check data permissions before sharing a reproduction bundle.

## Run the synthetic example

From a clean checkout, install dependencies in your active environment. On Windows replace `python3` with `py -3`. Use a fresh demo directory for each run.

```bash
python3 -m pip install -r requirements.txt
python3 run.py doctor
python3 run.py extract --input examples/reference.png --session demo/scan
python3 run.py inspect --data examples/data.csv
python3 run.py build --profile demo/scan/profile.json --plan examples/plan.json --data examples/data.csv --out demo/result
python3 run.py check --out demo/result --data examples/data.csv
python3 demo/result/reproduce.py demo/reproduced
python3 tests/test_figure.py
```

Open `demo/result/figure.pdf` and `demo/result/review.html`. Use `--live` on build to follow progress in a separate local browser view. The scripts need no external API key. Reports may contain source material. Check your agent's data settings separately.

Tested locally on macOS. Windows support is implemented but has not been verified on Windows hardware. The review interface uses Chinese labels.

[Agent workflow](SKILL.md) · [File format](references/plot.md)

[Taionis Word](https://github.com/RongpengGong/Taionis-Word) · [Taionis image AI](https://github.com/RongpengGong/Taionis-image-AI) · [Taionis image PPT](https://github.com/RongpengGong/Taionis-image-PPT) · [Taionis image Excel](https://github.com/RongpengGong/Taionis-image-Excel) · [Taionis PPT](https://github.com/RongpengGong/Taionis-PPT)
