#!/usr/bin/env python3
"""data.json + 이미지 -> 단일 HTML 학습 사이트.

사용법: python3 build.py <data.json> <out.html> [--max-img-width 1100]
data.json 안의 이미지 경로(unit.mindmap, topic.figures, item.figure)는
data.json 위치 기준 상대경로. 모두 JPEG data URI로 인라인한다.
"""
import base64, io, json, sys, argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "template.html"


def collect_paths(d):
    paths = []
    for u in d["units"]:
        if u.get("mindmap"):
            paths.append(u["mindmap"])
        for t in u["topics"]:
            for f in t.get("figures", []) or []:
                paths.append(f if isinstance(f, str) else f["src"])
            for it in t.get("test_set", []):
                if it.get("figure"):
                    paths.append(it["figure"])
    return list(dict.fromkeys(paths))


def encode(path, max_w):
    try:
        from PIL import Image
        im = Image.open(path)
        im = im.convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, round(im.height * max_w / im.width)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=78, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        ext = path.suffix.lower().lstrip(".").replace("jpg", "jpeg")
        return f"data:image/{ext};base64," + base64.b64encode(path.read_bytes()).decode()


def safe_json(obj):
    s = json.dumps(obj, ensure_ascii=False)
    return s.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--max-img-width", type=int, default=1100)
    a = ap.parse_args()

    data_path = Path(a.data).resolve()
    d = json.loads(data_path.read_text(encoding="utf-8"))
    imgs, missing = {}, []
    for p in collect_paths(d):
        fp = (data_path.parent / p)
        if fp.exists():
            imgs[p] = encode(fp, a.max_img_width)
        else:
            missing.append(p)

    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("__TITLE__", d.get("title", "학습 사이트").replace("<", "&lt;"))
    html = html.replace("/*__DATA__*/null", safe_json(d), 1)
    html = html.replace("/*__IMG__*/{}", safe_json(imgs), 1)
    Path(a.out).write_text(html, encoding="utf-8")

    n_items = sum(len(t["test_set"]) for u in d["units"] for t in u["topics"])
    size = Path(a.out).stat().st_size / 1024 / 1024
    print(f"OK {a.out}  주제 {sum(len(u['topics']) for u in d['units'])}개 · 문제 {n_items}개 · 이미지 {len(imgs)}개 · {size:.1f}MB")
    if missing:
        print("WARN 찾지 못한 이미지:", *missing, sep="\n  ")


if __name__ == "__main__":
    main()
