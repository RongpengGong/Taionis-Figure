"""Small local CLI, file and preview primitives shared by Taionis skills."""

import argparse
import base64
import hashlib
import json
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "Taionis Figure"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)


def fresh(path):
    d = Path(path).resolve()
    d.mkdir(parents=True, exist_ok=False)
    return d


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def require(test, reason):
    if not test:
        raise ValueError(reason)


def uri(path):
    path = Path(path)
    return (
        "data:image/"
        + path.suffix[1:].replace("jpg", "jpeg")
        + ";base64,"
        + base64.b64encode(path.read_bytes()).decode()
    )


def doctor():
    return dict(
        skill=NAME,
        platform=sys.platform,
        python=sys.version.split()[0],
        version="1.0.0",
    )


_running = None


def cli(fn):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = fn()
        print(
            json.dumps(
                {"ok": True, **result}, ensure_ascii=False, default=str, allow_nan=False
            )
        )
    except Exception as e:
        if _running:
            try:
                _running(0, "error")
            except OSError:
                pass
        print(
            json.dumps(
                {"ok": False, "error": str(e), "type": type(e).__name__},
                ensure_ascii=False,
            )
        )
        sys.exit(1)


def parse(spec):
    parser = argparse.ArgumentParser(prog=NAME)
    subs = parser.add_subparsers(dest="cmd", required=True)
    for name, args in {"doctor": {}, **spec}.items():
        p = subs.add_parser(name)
        for k, v in args.items():
            opt = (
                {"required": True}
                if v is ...
                else {"action": "store_true"}
                if v is False
                else {"default": v, "type": type(v)}
                if v is not None
                else {}
            )
            p.add_argument("--" + k.replace("_", "-"), **opt)
    return parser.parse_args()


def pdf_page(path, index=1, scale=2):
    import pypdfium2 as pdf

    doc = pdf.PdfDocument(path)
    try:
        require(1 <= index <= len(doc), "Page out of range")
        page = doc[index - 1]
        w, h = page.get_size()
        require(w * h * scale * scale <= 45000000, "Page too large")
        bitmap = page.render(scale=scale)
        image = bitmap.to_pil().convert("RGB").copy()
        bitmap.close()
        page.close()
        return image, len(doc)
    finally:
        doc.close()


def report(folder, subtitle, steps, pairs, notes):
    payload = dict(
        name=NAME,
        subtitle=subtitle,
        steps=steps,
        notes=notes,
        pairs=[
            [title, uri(left) if left else None, uri(right) if right else None]
            for title, left, right in pairs
        ],
    )
    src = (
        (ROOT / "assets/review.html")
        .read_text(encoding="utf-8")
        .replace("LOGO_URI", uri(ROOT / "assets/taionis-logo.png"))
        .replace(
            "PAYLOAD_JSON",
            json.dumps(payload, ensure_ascii=False, default=str).replace(
                "<", r"\u003c"
            ),
        )
    )
    with (folder / "review.html").open("x", encoding="utf-8") as f:
        f.write(src)
    return folder / "review.html"


def live(folder, steps, enabled):
    if not enabled:
        return lambda *_: None
    report(folder, "正在处理 · 本地实时进度", steps, [], [])
    out = folder / "live.html"
    (folder / "review.html").rename(out)

    def tick(n, status="working"):
        tmp = folder / "state.tmp"
        tmp.write_text(
            "window.advance(" + str(n) + "," + json.dumps(status) + ")",
            encoding="utf-8",
        )
        tmp.replace(folder / "state.js")
        if status == "working":
            time.sleep(0.32)

    global _running
    _running = tick
    tick(0)
    webbrowser.open(out.as_uri())
    return tick
