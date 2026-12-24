"""Portable rendering entry point. Copy together with plot.json and data.json."""

import hashlib
import json
import math
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, is_color_like


def need(test, msg):
    if not test:
        raise ValueError(msg)


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def selected(spec):
    result = []
    for p in spec["panels"]:
        need(
            p.get("kind") in ("line", "scatter", "bar", "box", "heatmap", "histogram"),
            "Unsupported plot kind",
        )
        need(
            isinstance(p["y"], list)
            and p["y"]
            and all(isinstance(s, str) for s in p["y"]),
            "Use a list of y column names",
        )
        need(len(set(p["y"])) == len(p["y"]), "Repeated y column")
        if p["kind"] in ("line", "scatter", "bar"):
            need(p.get("x"), "Select an x column")
        result.extend(
            [v for v in [p.get("x"), *p["y"], *p.get("errors", {}).values()] if v]
        )
    return list(dict.fromkeys(result))


def nums(values, key):
    result = []
    for i, v in enumerate(values, 2):
        try:
            if v is None or str(v).strip() == "":
                raise ValueError
            n = float(v)
            if not np.isfinite(n):
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError(
                f"Missing/non-numeric value in {key}, row {i}. Resolve explicitly before plotting."
            )
        result.append(n)
    return np.array(result)


def font_choice(name):
    available = {f.name for f in font_manager.fontManager.ttflist}
    names = [
        name,
        "Arial",
        "DejaVu Sans",
        "PingFang SC",
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "Songti SC",
        "SimSun",
        "Arial Unicode MS",
    ]
    return list(dict.fromkeys(n for n in names if n and n in available)) or [
        "DejaVu Sans"
    ]


def draw(data, spec, folder, progress=None):
    need(
        digest(data) == spec["data_sha256"],
        "Data snapshot changed. Run a new build for a new dataset.",
    )
    need(1 <= len(spec["panels"]) <= 16, "Select 1–16 panels")
    fields = selected(spec)
    need(all(k in data and len(data[k]) for k in fields), "Missing columns")
    need(len({len(data[k]) for k in fields}) == 1, "Unequal column lengths")
    style = spec["style"]
    colors = style["palette"]
    need(colors and all(is_color_like(c) for c in colors), "Invalid palette")
    cols = int(spec.get("columns", 1))
    need(1 <= cols <= len(spec["panels"]), "Invalid column count")
    rows = math.ceil(len(spec["panels"]) / cols)
    width = float(spec.get("width_mm", 180)) / 25.4
    height = float(spec.get("height_mm", 95 * rows)) / 25.4
    dpi = int(spec.get("dpi", 300))
    need(
        1 <= width <= 24
        and 1 <= height <= 30
        and 72 <= dpi <= 900
        and width * height * dpi**2 < 65000000,
        "Choose smaller dimensions or DPI",
    )
    font = font_choice(style.get("font"))
    color = style.get("ink", "#202735")
    bg = style.get("background", "#FFFFFF")
    fs = float(style.get("font_pt", 9))
    lw = float(style.get("line_pt", 1.6))
    plt.rcParams.update(
        {
            "font.family": font,
            "font.size": fs,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "axes.linewidth": style.get("axis_pt", 0.8),
            "axes.spines.right": style.get("box", False),
            "axes.spines.top": style.get("box", False),
            "axes.labelcolor": color,
            "axes.edgecolor": color,
            "text.color": color,
            "xtick.color": color,
            "ytick.color": color,
            "figure.facecolor": bg,
            "axes.facecolor": bg,
            "axes.unicode_minus": False,
            "legend.frameon": False,
            "axes.labelsize": fs,
            "legend.fontsize": fs * 0.87,
            "svg.hashsalt": "taionis",
            "text.usetex": False,
            "text.parse_math": False,
        }
    )
    records = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig, axes = plt.subplots(
            rows, cols, figsize=(width, height), layout="constrained", squeeze=False
        )
        if spec.get("title"):
            fig.suptitle(spec["title"], fontsize=fs * 1.35, fontweight="bold")
        color_map = {}
        for i, p in enumerate(spec["panels"]):
            if progress:
                progress(i)
            ax = axes.flat[i]
            kind = p["kind"]
            ys = p["y"]
            errors = p.get("errors", {})
            need(
                set(errors) <= set(ys)
                and (not errors or kind in ("bar", "line", "scatter")),
                "Invalid error column mapping",
            )
            y = [nums(data[k], k) for k in ys]
            raw = data.get(p.get("x"))
            if raw is not None:
                need(
                    all(v is not None and str(v).strip() for v in raw), "Empty x labels"
                )
            if kind in ("scatter", "line"):
                x = nums(raw, p["x"])
            elif raw is not None:
                x = np.arange(len(raw))
            ax.set_axisbelow(True)
            if style.get("grid", False) and kind != "heatmap":
                ax.grid(axis="y", color=color, alpha=0.15, linewidth=0.55)
            labels = p.get("labels", {})
            palette = []
            for key in ys:
                identity = labels.get(key, key)
                if identity not in color_map:
                    color_map[identity] = colors[len(color_map) % len(colors)]
                palette.append(p.get("colors", {}).get(key, color_map[identity]))
            if kind == "heatmap":
                mat = np.column_stack(y)
                cmap = LinearSegmentedColormap.from_list(
                    "reference", style.get("heat_colors", ["#F1F6FC", colors[0]])
                )
                heat = ax.imshow(mat, aspect="auto", cmap=cmap, interpolation="nearest")
                ax.set_xticks(np.arange(len(ys)), [labels.get(k, k) for k in ys])
                if raw is not None:
                    ax.set_yticks(x, list(map(str, raw)))
                fig.colorbar(heat, ax=ax, shrink=0.8, label=p.get("scale_label", ""))
            elif kind == "box":
                bp = ax.boxplot(
                    y,
                    patch_artist=True,
                    showfliers=True,
                    medianprops={"color": color},
                    widths=0.52,
                )
                for patch, c in zip(bp["boxes"], palette):
                    patch.set_facecolor(c)
                    patch.set_alpha(0.75)
                ax.set_xticks(range(1, len(ys) + 1), [labels.get(k, k) for k in ys])
            else:
                if kind == "histogram":
                    bins = int(p.get("bins", 12))
                    need(1 <= bins <= 300, "Use 1–300 bins")
                    edges = np.histogram_bin_edges(np.concatenate(y), bins=bins)
                for j, (key, arr, c) in enumerate(zip(ys, y, palette)):
                    label = labels.get(key, key)
                    err = (
                        nums(data[errors[key]], errors[key]) if key in errors else None
                    )
                    if err is not None:
                        need(np.min(err) >= 0, "Error magnitudes must be nonnegative")
                    pos = None
                    if kind == "bar":
                        w = 0.76 / len(ys)
                        pos = x + (j - (len(ys) - 1) / 2) * w
                        ax.bar(pos, arr, width=0.91 * w, color=c, label=label)
                    elif kind == "line":
                        pos = x
                        ax.plot(
                            x,
                            arr,
                            color=c,
                            label=label,
                            lw=lw,
                            marker=p.get("marker", ["o", "s", "^", "D"][j % 4]),
                            markersize=4.2,
                            markeredgewidth=0.6,
                            markeredgecolor=bg,
                        )
                    elif kind == "scatter":
                        pos = x
                        ax.scatter(
                            x,
                            arr,
                            color=c,
                            label=label,
                            s=21,
                            alpha=0.83,
                            edgecolors=bg,
                            linewidths=0.45,
                            marker=["o", "s", "^", "D"][j % 4],
                        )
                    elif kind == "histogram":
                        ax.hist(arr, bins=edges, color=c, alpha=0.65, label=label)
                    if err is not None:
                        ax.errorbar(
                            pos,
                            arr,
                            yerr=err,
                            fmt="none",
                            ecolor=color,
                            capsize=2,
                            lw=0.8,
                        )
                if kind == "bar":
                    ax.set_xticks(x, list(map(str, raw)))
                if len(ys) > 1 or p.get("legend"):
                    ax.legend(loc=p.get("legend_loc", "best"))
            if p.get("yscale") == "log":
                need(
                    kind in ("scatter", "line", "box")
                    and min(np.min(a) for a in y) > 0,
                    "Log y requires positive data",
                )
                ax.set_yscale("log")
            ax.set_xlabel(p.get("xlabel", p.get("x") or ""))
            ax.set_ylabel(p.get("ylabel", ys[0] if len(ys) == 1 else ""))
            ax.tick_params(axis="x", labelrotation=p.get("rotation", 0))
            tag = chr(65 + i) + "   " if len(spec["panels"]) > 1 else ""
            ax.set_title(
                tag + p.get("title", ""),
                loc="left",
                fontweight="bold",
                fontsize=fs * 1.1,
                pad=10,
            )
            records.append(
                dict(
                    kind=kind,
                    rows=len(y[0]),
                    columns=ys,
                    error_columns=errors,
                    range_by_series={
                        k: [float(min(v)), float(max(v))] for k, v in zip(ys, y)
                    },
                )
            )
        for ax in list(axes.flat)[len(records) :]:
            ax.remove()
        fig.canvas.draw()
        for ext in ("svg", "pdf", "png"):
            path = folder / ("figure." + ext)
            with path.open("xb") as f:
                fig.savefig(f, format=ext, dpi=dpi, bbox_inches=None)
        plt.close(fig)
        messages = list(dict.fromkeys(str(m.message) for m in caught))
    return dict(
        panels=records,
        fonts=font,
        python=sys.version.split()[0],
        matplotlib=matplotlib.__version__,
        numpy=np.__version__,
        warnings=messages[:30],
        data_sha256=digest(data),
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "reproduced"
    dest.mkdir(parents=True, exist_ok=False)

    def load(name):
        return json.loads((root / name).read_text(encoding="utf-8"))

    print(
        json.dumps(draw(load("data.json"), load("plot.json"), dest), ensure_ascii=False)
    )
