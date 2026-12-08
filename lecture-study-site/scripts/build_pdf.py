#!/usr/bin/env python3
"""data.json -> 출력용 학습 PDF (A4).

사용법: python3 build_pdf.py <data.json> <out.pdf> [--keep-html]
구성: 표지·목차 → 단원마다 [주제별 핵심 정리 + 문제] → 그 단원 정답과 해설 (새 쪽)
계산 문제는 범위의 가운데 값으로 고정해 문제와 정답이 맞게 나온다.
필요: google-chrome / chromium (headless). 없으면 playwright 로 시도.
"""
import argparse, base64, html, io, json, math, re, shutil, subprocess, sys, tempfile
from pathlib import Path

CIRC = "①②③④⑤⑥⑦⑧"


def esc(s):
    return html.escape(str(s if s is not None else ""))


def fmt(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s.replace("\n", "<br>")


def filled(text):
    """빈칸을 정답으로 채우고 굵게: 핵심 정리용"""
    return re.sub(r"\{\{(.+?)\}\}", lambda m: f"<b>{esc(m.group(1).split('|')[0])}</b>",
                  fmt(text).replace("{{", "{{").replace("}}", "}}"))


def blanked(text):
    return re.sub(r"\{\{(.+?)\}\}", '<span class="ul"></span>', fmt(text))


def numeric(it):
    v = {}
    for k, r in (it.get("vars") or {}).items():
        lo, hi = r[0], r[1]
        step = r[2] if len(r) > 2 else 1
        n = math.floor((hi - lo) / step)
        v[k] = round(lo + (n // 2) * step, 6)
        if float(v[k]).is_integer():
            v[k] = int(v[k])
    expr = it.get("formula", "").replace("Math.", "math.")
    try:
        ans = eval(expr, {"math": math, "__builtins__": {}}, v)
    except Exception:
        ans = float("nan")
    d = it.get("digits", 2)
    a = round(float(ans), d)
    a = int(a) if d == 0 else a

    def fill(s):
        return re.sub(r"\{(\w+)\}", lambda m: str(a) if m.group(1) == "answer" else str(v.get(m.group(1), m.group(0))), s or "")
    return fill(it.get("q")), fill(it.get("explain")), a


def img_uri(base, p, max_w=900):
    fp = base / p
    if not fp.exists():
        return None
    try:
        from PIL import Image
        im = Image.open(fp).convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, round(im.height * max_w / im.width)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        return "data:image/jpeg;base64," + base64.b64encode(fp.read_bytes()).decode()


CSS = """
@page{size:A4;margin:16mm 15mm 16mm}
*{box-sizing:border-box}
body{margin:0;font:10.5pt/1.6 'Noto Sans KR','Noto Sans CJK KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#111}
h1{font-size:24pt;margin:0 0 4pt;line-height:1.2}
.sub{color:#555;margin:0 0 18pt}
.toc td{padding:3pt 10pt 3pt 0;vertical-align:top}
.toc td.n{color:#666;text-align:right}
h2{font-size:16pt;margin:0 0 10pt;padding-bottom:4pt;border-bottom:2pt solid #111;break-after:avoid}
h3{font-size:12.5pt;margin:14pt 0 6pt;break-after:avoid}
.pb{break-before:page}
.sum{border:1pt solid #999;border-radius:5pt;padding:8pt 11pt;margin:0 0 9pt;break-inside:avoid}
.sum .lb{font-size:8.5pt;font-weight:700;letter-spacing:.06em;color:#666;margin-bottom:3pt}
.flow{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6pt;margin-bottom:6pt}
.flow div{border-left:2.5pt solid #bbb;padding-left:6pt;font-size:9.5pt}
.flow div:nth-child(2){border-color:#111}
.flow b.t{display:block;font-size:8pt;color:#666}
.sum ul{margin:2pt 0 0;padding-left:15pt}
.sum li{margin:1.5pt 0}
.q{break-inside:avoid;margin:0 0 9pt}
.q .no{font-weight:700;margin-right:3pt}
.tag{display:inline-block;font-size:7.5pt;border:.8pt solid #888;border-radius:8pt;padding:0 5pt;margin-right:4pt;vertical-align:1pt}
.ch{margin:3pt 0 0 14pt}
.ch div{margin:1pt 0}
pre{background:#f2f2f2;border-radius:4pt;padding:6pt 8pt;font:9.5pt/1.45 'JetBrains Mono','DejaVu Sans Mono',monospace;margin:4pt 0;white-space:pre-wrap}
code{font-family:'JetBrains Mono','DejaVu Sans Mono',monospace;font-size:.95em}
.ul{display:inline-block;min-width:5em;border-bottom:.8pt solid #111;margin:0 2pt}
.line{border-bottom:.6pt solid #bbb;height:18pt}
.ansline{margin-top:4pt;color:#666}
.blank{margin:0 0 4pt}
figure{margin:5pt 0;text-align:center}figure img{max-width:62%;max-height:150pt;border:.6pt solid #ccc}
figcaption{font-size:8.5pt;color:#666}
.key{columns:1}
.key .k{break-inside:avoid;margin:0 0 5pt}
.key .k b{margin-right:4pt}
.key .ex{color:#333}
.kh{font-size:11pt;margin:10pt 0 4pt;break-after:avoid}
"""


def build(d, base):
    units = d["units"]
    out = [f"<h1>{esc(d['title'])}</h1>"]
    if d.get("subtitle"):
        out.append(f"<p class='sub'>{esc(d['subtitle'])}</p>")
    out.append("<table class='toc'>")
    for u in units:
        nq = sum(len(t["test_set"]) for t in u["topics"])
        out.append(f"<tr><td><b>{esc(u['name'])}</b><br><span style='color:#555'>{' · '.join(esc(t['name']) for t in u['topics'])}</span></td><td class='n'>{nq}문제</td></tr>")
    out.append("</table>")

    for u in units:
        out.append(f"<section class='pb'><h2>{esc(u['name'])}</h2>")
        n = 0
        keys = []
        for t in u["topics"]:
            out.append(f"<h3>{esc(t['name'])}</h3>")
            # 핵심 정리
            box = ["<div class='sum'><div class='lb'>핵심 정리</div>"]
            ch = t.get("chain")
            if ch:
                box.append(f"<div class='flow'><div><b class='t'>앞의 문제</b>{fmt(ch.get('before'))}</div><div><b class='t'>이 도구</b>{fmt(ch.get('tool'))}</div><div><b class='t'>남는 한계</b>{fmt(ch.get('limit'))}</div></div>")
            pts = t.get("summary") or [tr["text"] for tr in t.get("training_set", [])]
            if pts:
                box.append("<ul>" + "".join(f"<li>{filled(p)}</li>" for p in pts) + "</ul>")
            box.append("</div>")
            out.append("".join(box))
            for f in (t.get("figures") or [])[:1]:
                p = f if isinstance(f, str) else f["src"]
                uri = img_uri(base, p)
                if uri:
                    cap = "" if isinstance(f, str) else esc(f.get("caption", ""))
                    out.append(f"<figure><img src='{uri}' alt=''>{f'<figcaption>{cap}</figcaption>' if cap else ''}</figure>")
            # 빈칸 확인 (summary가 따로 있을 때만: 없으면 정리와 같은 문장이라 생략)
            if t.get("summary") and t.get("training_set"):
                for tr in t["training_set"]:
                    out.append(f"<div class='blank'>□ {blanked(tr['text'])}</div>")
                    for a in re.findall(r"\{\{(.+?)\}\}", tr["text"]):
                        keys.append(("빈칸", t["name"], a.split("|")[0], ""))
            # 문제
            for it in t["test_set"]:
                n += 1
                ty = it["type"]
                if ty == "numeric":
                    q, ex, a = numeric(it)
                else:
                    q, ex = it.get("q"), it.get("explain")
                tag = f"<span class='tag'>{esc(it['source'])}</span>" if it.get("source") else ""
                star = " " + "★" * it["difficulty"] if it.get("difficulty") else ""
                s = [f"<div class='q'><span class='no'>{n}.</span>{tag}{fmt(q)}<span style='color:#888;font-size:8.5pt'>{star}</span>"]
                if it.get("code"):
                    s.append(f"<pre>{esc(it['code'])}</pre>")
                if it.get("figure") and (uri := img_uri(base, it["figure"])):
                    s.append(f"<figure><img src='{uri}' alt=''></figure>")
                if ty == "mcq":
                    s.append("<div class='ch'>" + "".join(f"<div>{CIRC[j]} {fmt(c)}</div>" for j, c in enumerate(it["choices"])) + "</div>")
                    a = f"{CIRC[it['answer']]} {it['choices'][it['answer']]}"
                elif ty == "ox":
                    s.append(" <span style='color:#555'>( O / X )</span>")
                    a = "O" if it["answer"] else "X"
                elif ty == "essay":
                    s.append("".join("<div class='line'></div>" for _ in range(5)))
                    a = it.get("model", "")
                    kw = [k.split("|")[0] for k in it.get("keywords", [])]
                    if kw:
                        ex = ((ex + " ") if ex else "") + "핵심 키워드: " + ", ".join(kw)
                elif ty == "short":
                    s.append("<div class='ansline'>답: <span class='ul' style='min-width:14em'></span></div>")
                    a = ([it["answer"]] if isinstance(it["answer"], str) else it["answer"])[0]
                else:
                    s.append("<div class='ansline'>답: <span class='ul' style='min-width:8em'></span></div>")
                s.append("</div>")
                out.append("".join(s))
                keys.append(("문제", n, a, ex or ""))
        # 정답과 해설
        out.append(f"<div class='pb key'><h2>{esc(u['name'])} · 정답과 해설</h2>")
        bl = [k for k in keys if k[0] == "빈칸"]
        if bl:
            out.append("<div class='kh'>빈칸</div>")
            by = {}
            for _, tn, a, _ in bl:
                by.setdefault(tn, []).append(a)
            out.append("".join(f"<div class='k'><b>{esc(tn)}</b>{esc(', '.join(v))}</div>" for tn, v in by.items()))
            out.append("<div class='kh'>문제</div>")
        for kind, no, a, ex in keys:
            if kind == "문제":
                out.append(f"<div class='k'><b>{no}.</b>{fmt(a)}{'<div class=ex>' + fmt(ex) + '</div>' if ex else ''}</div>")
        out.append("</div></section>")
    return f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><title>{esc(d['title'])}</title><style>{CSS}</style></head><body>{''.join(out)}</body></html>"


def to_pdf(html_path, pdf_path):
    chrome = next((shutil.which(c) for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if chrome:
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True, capture_output=True, timeout=180)
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(html_path.as_uri())
        pg.pdf(path=str(pdf_path), prefer_css_page_size=True)
        b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--keep-html", action="store_true")
    a = ap.parse_args()
    dp = Path(a.data).resolve()
    d = json.loads(dp.read_text(encoding="utf-8"))
    doc = build(d, dp.parent)
    out = Path(a.out).resolve()
    hp = out.with_suffix(".print.html")
    hp.write_text(doc, encoding="utf-8")
    to_pdf(hp, out)
    if not a.keep_html:
        hp.unlink()
    pages = "?"
    if shutil.which("pdfinfo"):
        m = re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(out)], capture_output=True, text=True).stdout)
        pages = m.group(1) if m else "?"
    print(f"OK {out}  {pages}쪽")


if __name__ == "__main__":
    main()
