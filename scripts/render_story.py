"""Build a portable, offline slide layout preview from local images and speaker notes."""
import argparse
import base64
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIME = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg"}


def render_slide(slide, number, source, images):
    title, section, notes = (escape(slide[k].strip()) for k in ("title", "section", "notes"))
    if not all((title, section, notes)):
        raise ValueError(f"Missing title, section or notes on slide {number}")
    layout = slide["layout"]
    if layout == "summary":
        body = "<ul>" + "".join(f"<li>{escape(t)}</li>" for t in slide["bullets"]) + "</ul>"
    elif layout in ("wide", "aside"):
        name = slide["image"]
        path = (images / name).resolve()
        if path.parent != images.resolve() or path.suffix not in MIME:
            raise ValueError("Images must be local PNG, JPG or SVG files in the image directory.")
        uri = "data:" + MIME[path.suffix] + ";base64," + base64.b64encode(path.read_bytes()).decode()
        body = f'<img src="{uri}" alt="{escape(slide["alt"])}">'
        if layout == "aside":
            body += (f'<aside><b>{escape(slide["label"])}</b>'
                     f'<strong>{escape(slide["value"])}</strong>')
            if slide.get("key"):
                body += f'<div>{escape(slide["key"])}</div>'
            body += '</aside>'
        elif slide.get("caption"):
            body += f'<p>{escape(slide["caption"])}</p>'
    else:
        raise ValueError(f"Unknown layout {layout}")
    return f'''<article>
<section aria-label="{title}"><header>{section}</header><h2>{title}</h2>
<div class="body {layout}">{body}</div>
<footer>{escape(source)}</footer><small>{number}</small></section>
<details><summary>発表原稿</summary><p>{notes}</p></details>
</article>'''


HTML = '''<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TITLE</title><style>
*{box-sizing:border-box}body{font-family:"Noto Sans JP","Hiragino Sans","Noto Sans CJK JP",sans-serif;
background:#eef1f4;color:black;margin:0;padding:1.6rem 0}main{width:min(96%,1080px);margin:auto}
article{margin:0 0 2.25rem;container-type:inline-size;box-shadow:0 1px 6px #25384a18}
section{width:100%;aspect-ratio:16/9;position:relative;background:white}
header,h2,footer,small,.body{position:absolute;margin:0;line-height:1.25}
header{left:.94%;top:1.4%;font-size:2.222cqw;font-weight:700}
h2{left:19.8%;width:60.4%;top:2.8%;font-size:2.5cqw;text-align:center}
footer,small{bottom:2.1%;font-size:1.389cqw}footer{right:8.3%;color:#505861}small{right:1.5%}
.body{inset:12% 4% 8%;font-size:2.222cqw;display:flex;align-items:center;justify-content:center}
.body img{object-fit:contain;min-height:0;min-width:0}
.aside img{height:94%;width:68%}aside{width:31%;margin-left:1%;padding:3.5% 0 3.5% 3.2%;
border-left:.13cqw solid #929ca6;line-height:1.55}
aside b,aside strong{display:block}
aside b{font-weight:500}aside strong{font-size:2.8cqw;color:#b40000;margin:.45em 0 0}
aside div{white-space:pre-line;margin-top:1.1em;font-size:1.95cqw}
.wide{flex-direction:column}.wide img{height:83%;width:90%;flex:0 1 auto}
.wide p{width:85%;margin:1.3% 0 0;border-top:.12cqw solid #9ca6ae;padding:1.5% 0 0;text-align:center}
.summary ul{width:90%;line-height:1.8;margin:0;padding-left:1.6em}
.summary li+li{margin-top:1.2em}.summary li::marker{color:#b40000}
details{background:#fafbfc;color:#25384a;padding:.8rem 1.4rem;font-size:1rem;border-top:1px solid #d4dbe2}
summary{cursor:pointer;font-weight:600}details p{line-height:1.8;max-width:46em;margin:1rem auto}
@page{size:720pt 405pt;margin:0}
@media print{body{padding:0;background:white}main{width:100%}article{break-after:page;margin:0;box-shadow:none}
article:last-child{break-after:auto}details{display:none}section{print-color-adjust:exact}}
</style><main>CONTENT</main></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--story", type=Path, default=ROOT / "assets" / "cue-study.json")
    args = parser.parse_args()
    data = json.loads(args.story.read_text(encoding="utf-8"))
    pages = [render_slide(s, i, data["source"], args.images)
             for i, s in enumerate(data["slides"], start=1)]
    if not pages or args.output.suffix != ".html":
        parser.error("Supply at least one slide and an .html destination.")
    result = HTML.replace("CONTENT", "\n".join(pages)).replace("TITLE", escape(data["title"]), 1)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(result)


if __name__ == "__main__":
    main()
