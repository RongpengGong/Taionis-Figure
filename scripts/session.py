"""Style measurement and data-driven plotting. Never digitizes values from a reference."""

import csv
import re
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from PIL import Image, ImageOps
from reproduce import digest, draw, font_choice, selected

from shared import (
    cli,
    doctor,
    fresh,
    live,
    parse,
    pdf_page,
    read,
    report,
    require,
    sha,
    write,
)


def source(path, sheet):
    path = Path(path)
    if path.suffix.lower() == ".xlsx":
        wb = load_workbook(path, read_only=True, data_only=False)
        require(
            sheet or len(wb.sheetnames) == 1,
            "Choose --sheet from " + str(wb.sheetnames),
        )
        ws = wb[sheet] if sheet else wb.active
        values = []
        for row in ws.iter_rows():
            require(
                not any(c.data_type in ("f", "e") for c in row),
                "Export evaluated values first. Formulas or error cells found.",
            )
            values.append(
                [
                    c.value.isoformat() if hasattr(c.value, "isoformat") else c.value
                    for c in row
                ]
            )
        wb.close()
    else:
        require(path.suffix.lower() in (".csv", ".tsv"), "Use UTF-8 CSV, TSV or XLSX")
        with path.open(encoding="utf-8-sig", newline="") as f:
            values = list(
                csv.reader(f, delimiter="\t" if path.suffix.lower() == ".tsv" else ",")
            )
    require(len(values) >= 2, "No data rows")
    keys = [str(k).strip() if k is not None else "" for k in values[0]]
    require(
        all(keys) and len(set(keys)) == len(keys), "Use unique, nonempty column names"
    )
    require(all(len(row) == len(keys) for row in values), "Ragged rows")
    return {name: list(col) for name, col in zip(keys, zip(*values[1:]))}


def hexcolor(v):
    return "#" + "".join("%02X" % int(x) for x in v)


def extract(a):
    path = Path(a.input)
    pdf = path.suffix.lower() == ".pdf"
    fonts = []
    if pdf:
        import pdfplumber

        im, total = pdf_page(path, a.page, 2.0)
        with pdfplumber.open(path) as book:
            fonts = [
                (c["fontname"].split("+")[-1], round(c["size"], 1))
                for c in book.pages[a.page - 1].chars
            ]
    else:
        with Image.open(path) as src:
            rgba = ImageOps.exif_transpose(src).convert("RGBA")
            im = Image.new("RGB", rgba.size, "white")
            im.paste(rgba, mask=rgba.getchannel("A"))
    if a.crop:
        box = list(map(int, a.crop.split(",")))
        require(
            0 <= box[0] < box[2] <= im.width and 0 <= box[1] < box[3] <= im.height,
            "Invalid crop",
        )
        im = im.crop(box)
    im.thumbnail((1800, 1500))
    arr = np.array(im, dtype=np.int16)
    q = im.quantize(48, method=Image.Quantize.MEDIANCUT)
    table = q.getpalette()
    freq = [table[i * 3 : i * 3 + 3] for n, i in sorted(q.getcolors(), reverse=True)]
    bg = freq[0]
    palette = []
    for rgb in freq[1:]:
        if max(rgb) - min(rgb) < 44 or np.linalg.norm(np.array(bg) - rgb) < 55:
            continue
        if min([np.linalg.norm(np.array(c) - rgb) for c in palette] or [999]) > 78:
            if any(
                np.linalg.norm(
                    np.array(rgb) - (np.array(c) * s + np.array(bg) * (1 - s))
                )
                < 24
                for c in palette
                for s in [0.25, 0.5, 0.75]
            ):
                continue
            palette.append(rgb)
        if len(palette) == 8:
            break
    gray = arr.mean(axis=2)
    dark = np.mean(bg) > 140
    ink = next(
        (
            x
            for x in freq
            if max(x) - min(x) < 38 and abs(np.mean(x) - np.mean(bg)) > 125
        ),
        [25, 36, 51] if dark else [255] * 3,
    )
    diff = np.abs(gray - np.mean(bg))
    horizontal = np.flatnonzero((diff > 48).mean(axis=1) > 0.38)
    vertical = np.flatnonzero((diff > 48).mean(axis=0) > 0.38)

    def lines(ids):
        return [
            g for g in np.split(ids, np.flatnonzero(np.diff(ids) > 1) + 1) if g.size
        ]

    hl, vl = lines(horizontal), lines(vertical)
    widths = [len(g) for g in hl + vl if len(g) < 10]
    grid = (
        len(lines(np.flatnonzero(((diff > 9) & (diff <= 47)).mean(axis=1) > 0.43))) >= 3
    )
    name, sz = Counter(fonts).most_common(1)[0][0] if fonts else ("DejaVu Sans", 9)
    style = dict(
        palette=list(map(hexcolor, palette)) or ["#24618F", "#BC5439", "#278574"],
        background=hexcolor(bg),
        ink=hexcolor(ink),
        font=re.sub("[-,](?:Regular|Bold|Italic).*", "", name),
        font_pt=max(7, min(14, sz)),
        axis_pt=round(max(0.45, min(1.6, float(np.median(widths or [2])) * 0.42)), 2),
        line_pt=1.65,
        grid=grid,
        box=len(hl) == 2 and len(vl) == 2,
    )
    d = fresh(a.session)
    im.save(d / "reference.png")
    profile = dict(
        schema="taionis-figure/1",
        reference_sha256=sha(d / "reference.png"),
        size_px=im.size,
        aspect=round(im.width / im.height, 4),
        style=style,
        measured=dict(
            horizontal_rules=len(hl),
            vertical_rules=len(vl),
            pdf_font_sample=bool(fonts),
            palette_fallback=not palette,
        ),
    )
    write(d / "profile.json", profile)
    return dict(session=d, **profile)


def build(a):
    profile = read(a.profile)
    require(profile["schema"] == "taionis-figure/1", "Invalid style profile")
    spec = read(a.plan)
    src = source(a.data, a.sheet)
    cols = selected(spec)
    require(
        all(k in src for k in cols), "Missing columns. Available: " + str(list(src))
    )
    data = {k: src[k] for k in cols}
    spec["style"] = {**profile["style"], **spec.get("style", {})}
    spec["data_sha256"] = digest(data)
    spec.setdefault("width_mm", 180)
    spec.setdefault(
        "height_mm", round(max(65, min(210, spec["width_mm"] / profile["aspect"])), 2)
    )
    steps = [
        (
            "面板 " + chr(65 + i),
            p.get("title") or p["kind"],
            p["kind"]
            + "　·　"
            + ", ".join(p["y"])
            + "　·　"
            + str(len(data[p["y"][0]]))
            + " 行",
        )
        for i, p in enumerate(spec["panels"])
    ]
    require(steps, "Add at least one panel")
    d = fresh(a.out)
    tick = live(d, steps, a.live)
    result = draw(data, spec, d, tick)
    write(d / "plot.json", spec)
    write(d / "data.json", data)
    shutil.copyfile(Path(__file__).with_name("reproduce.py"), d / "reproduce.py")
    with (d / "requirements.txt").open("x", encoding="utf-8") as f:
        f.write(f"matplotlib=={result['matplotlib']}\nnumpy=={result['numpy']}\n")
    result.update(
        source_sha256=sha(a.data),
        sheet=a.sheet,
        artifacts={
            p: sha(d / p)
            for p in (
                "plot.json",
                "figure.svg",
                "figure.png",
                "figure.pdf",
                "reproduce.py",
            )
        },
    )
    write(d / "check.json", result)
    ref = Path(a.profile).parent / "reference.png"
    if not ref.is_file() or sha(ref) != profile.get("reference_sha256"):
        ref = None
    notes = [
        f"共 {len(steps)} 个面板，使用 {len(cols)} 列原始数据。",
        "数据来自表格，参考图仅用于测量风格。",
        "复现文件包含所选数据列，分享前请检查。",
        *result["warnings"],
    ]
    review = report(
        d, "科研图风格与数据复核", steps, [("科研图", ref, d / "figure.png")], notes
    )
    tick(len(steps) - 1, "done")
    return dict(
        output=d, review=review, panels=result["panels"], warnings=result["warnings"]
    )


def main():
    a = parse(
        {
            "extract": dict(input=..., session=..., page=1, crop=None),
            "inspect": dict(data=..., sheet=None),
            "build": dict(
                profile=..., data=..., sheet=None, plan=..., out=..., live=False
            ),
            "check": dict(out=..., data=None),
        }
    )
    if a.cmd == "doctor":
        return dict(**doctor(), fonts=font_choice("Arial"))
    if a.cmd == "extract":
        return extract(a)
    if a.cmd == "inspect":
        data = source(a.data, a.sheet)
        return dict(
            columns=list(data),
            rows=len(next(iter(data.values()))),
            missing={
                k: sum(v is None or str(v).strip() == "" for v in col)
                for k, col in data.items()
            },
        )
    if a.cmd == "build":
        return build(a)
    folder = Path(a.out)
    audit = read(folder / "check.json")
    data = read(folder / "data.json")
    require(digest(data) == audit["data_sha256"], "Data snapshot differs")
    for k, v in audit["artifacts"].items():
        require(
            k in ("plot.json", "figure.svg", "figure.png", "figure.pdf", "reproduce.py")
            and sha(folder / k) == v,
            "Changed artifact",
        )
    if a.data:
        require(sha(a.data) == audit["source_sha256"], "Source differs")
        src = source(a.data, audit["sheet"])
        require(data == {k: src[k] for k in data}, "Selected values differ")
    return dict(
        panels=audit["panels"], source_checked=bool(a.data), warnings=audit["warnings"]
    )


if __name__ == "__main__":
    cli(main)
