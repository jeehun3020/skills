#!/usr/bin/env python3
"""강의자료 PDF -> 페이지별 텍스트 + 페이지 이미지.

사용법: python3 extract.py <out_dir> <a.pdf> [b.pdf ...] [--dpi 80] [--ocr]
결과:
  out_dir/<pdf이름>/p001.jpg ...      (그림으로 쓸 페이지 이미지)
  out_dir/<pdf이름>/text.json         [{"page":1,"text":"...","ocr":false}, ...]
  out_dir/index.json                  pdf별 페이지 수와 텍스트 없는 페이지 목록
텍스트가 거의 없는 페이지(스캔본, 그림 슬라이드)는 --ocr 일 때 tesseract(kor+eng)로 읽는다.
필요 도구: pdftotext, pdftoppm (poppler-utils). OCR은 tesseract.
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def page_count(pdf):
    for line in run(["pdfinfo", str(pdf)]).splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("--dpi", type=int, default=80)
    ap.add_argument("--ocr", action="store_true")
    a = ap.parse_args()
    for tool in ("pdftotext", "pdftoppm", "pdfinfo"):
        if not shutil.which(tool):
            sys.exit(f"{tool}가 없어요: apt-get install -y poppler-utils")
    if a.ocr and not shutil.which("tesseract"):
        print("WARN tesseract 없음, OCR 건너뜀", file=sys.stderr)
        a.ocr = False

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    index = {}
    for pdf in map(Path, a.pdfs):
        d = out / pdf.stem
        d.mkdir(exist_ok=True)
        n = page_count(pdf)
        subprocess.run(["pdftoppm", "-jpeg", "-jpegopt", "quality=75", "-r", str(a.dpi), str(pdf), str(d / "p")], check=True)
        # pdftoppm은 p-01.jpg / p-001.jpg 식으로 자릿수가 바뀌므로 p001.jpg로 통일
        for f in d.glob("p-*.jpg"):
            f.rename(d / f"p{int(f.stem.split('-')[1]):03d}.jpg")
        pages, empty = [], []
        for i in range(1, n + 1):
            txt = run(["pdftotext", "-layout", "-f", str(i), "-l", str(i), str(pdf), "-"]).strip()
            used_ocr = False
            if len(txt) < 25:
                empty.append(i)
                if a.ocr:
                    hi = d / f"_ocr{i:03d}"
                    subprocess.run(["pdftoppm", "-png", "-r", "200", "-f", str(i), "-l", str(i), "-singlefile", str(pdf), str(hi)], check=True)
                    txt = run(["tesseract", str(hi) + ".png", "-", "-l", "kor+eng"]).strip()
                    (Path(str(hi) + ".png")).unlink(missing_ok=True)
                    used_ocr = True
            pages.append({"page": i, "image": f"{pdf.stem}/p{i:03d}.jpg", "text": txt, "ocr": used_ocr})
        (d / "text.json").write_text(json.dumps(pages, ensure_ascii=False, indent=1), encoding="utf-8")
        index[pdf.stem] = {"pages": n, "low_text_pages": empty}
        print(f"{pdf.name}: {n}쪽, 텍스트 거의 없는 쪽 {len(empty)}개" + (" (OCR함)" if a.ocr and empty else ""))
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
