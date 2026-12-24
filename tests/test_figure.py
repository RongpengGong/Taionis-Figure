"""Run every supported panel and reproduce from an independent snapshot."""

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import Workbook

root = Path(__file__).resolve().parents[1]


def call(*args, ok=True):
    cp = subprocess.run(
        [sys.executable, str(root / "run.py"), *map(str, args)], capture_output=True
    )
    data = json.loads(cp.stdout)
    assert data["ok"] == ok, data
    return data


with tempfile.TemporaryDirectory() as temp:
    d = Path(temp)
    wb = Workbook()
    with (root / "examples/data.csv").open() as f:
        for i, row in enumerate(csv.reader(f)):
            wb.active.append(row if i == 0 else list(map(float, row)))
    wb.save(d / "data.xlsx")
    call("extract", "--input", root / "examples/reference.png", "--session", d / "scan")
    spec = json.loads((root / "examples/plan.json").read_text())
    spec.update(height_mm=200, dpi=130)
    for k in ("heatmap", "scatter", "histogram", "box"):
        item = {"kind": k, "y": ["North", "South"]}
        if k in ("heatmap", "scatter"):
            item["x"] = "Hour"
        spec["panels"].append(item)
    (d / "plan.json").write_text(json.dumps(spec))
    args = [
        "build",
        "--data",
        d / "data.xlsx",
        "--profile",
        d / "scan/profile.json",
        "--plan",
        d / "plan.json",
    ]
    out = d / "out"
    call(*args, "--out", out)
    result = call("check", "--out", out, "--data", d / "data.xlsx")
    assert result["source_checked"] and len(result["panels"]) == 6
    assert result["panels"][0]["range_by_series"]["North"] == [16.3, 23.2]
    subprocess.run(
        [sys.executable, str(out / "reproduce.py")], check=True, capture_output=True
    )
    assert (out / "figure.png").read_bytes() == (
        out / "reproduced/figure.png"
    ).read_bytes()
    wb.active["B3"] = None
    wb.save(d / "data.xlsx")
    call(*args, "--out", d / "bad", ok=False)
    call("check", "--out", out, "--data", d / "data.xlsx", ok=False)
    wb.active["B3"] = "=1+2"
    wb.save(d / "data.xlsx")
    call("inspect", "--data", d / "data.xlsx", ok=False)
print(
    "Six panels, XLSX, independent reproduction, missing values, formula and source change checks passed."
)
