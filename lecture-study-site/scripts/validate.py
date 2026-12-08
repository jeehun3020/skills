#!/usr/bin/env python3
"""data.json 검사. 오류가 있으면 exit 1.

사용법: python3 validate.py <data.json> [--mindmap-nodes nodes.txt]
nodes.txt: 마인드맵에서 읽은 노드 이름을 한 줄에 하나씩. 어느 주제의
name / mindmap_path 에도 안 걸린 노드를 '누락'으로 알려준다.
"""
import json, sys, argparse, re
from collections import Counter
from pathlib import Path

TYPES = {"mcq", "ox", "short", "numeric", "essay"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--mindmap-nodes")
    a = ap.parse_args()
    d = json.loads(Path(a.data).read_text(encoding="utf-8"))
    err, warn = [], []
    ids = Counter()
    mcq_pos, types, diffs, sources = Counter(), Counter(), Counter(), Counter()

    if not d.get("title"):
        err.append("title 없음")
    if not d.get("units"):
        err.append("units 비어 있음")
    for u in d.get("units", []):
        if not u.get("topics"):
            err.append(f"[{u.get('name')}] topics 비어 있음")
        for t in u.get("topics", []):
            tid = t.get("id")
            where = f"[{u.get('name')} › {t.get('name')}]"
            if not tid:
                err.append(f"{where} id 없음")
            ids[tid] += 1
            if not t.get("summary"):
                warn.append(f"{where} summary(핵심 정리) 없음, PDF에는 빈칸 문장으로 대신 들어감")
            if not t.get("chain"):
                warn.append(f"{where} chain(앞의 문제→이 도구→남는 한계) 없음")
            for tr in t.get("training_set", []):
                if tr.get("level") not in ("visible", "vivid"):
                    err.append(f"{where} training_set level은 visible/vivid")
                if "{{" not in tr.get("text", ""):
                    warn.append(f"{where} 빈칸 없는 training 문장: {tr.get('text','')[:30]}")
                if tr.get("text", "").count("{{") != tr.get("text", "").count("}}"):
                    err.append(f"{where} 빈칸 괄호 짝이 안 맞음")
            ts = t.get("test_set", [])
            if len(ts) < 4:
                warn.append(f"{where} 문제가 {len(ts)}개뿐 (주제당 8개 이상 권장)")
            for i, it in enumerate(ts):
                w = f"{where} #{i+1}"
                ty = it.get("type")
                types[ty] += 1
                if it.get("source"):
                    sources[it["source"]] += 1
                if ty not in TYPES:
                    err.append(f"{w} 알 수 없는 type {ty}")
                    continue
                if not it.get("q"):
                    err.append(f"{w} q 없음")
                if it.get("difficulty"):
                    diffs[it["difficulty"]] += 1
                if ty == "mcq":
                    ch = it.get("choices", [])
                    if not 3 <= len(ch) <= 6:
                        err.append(f"{w} 선택지 3~6개")
                    if not isinstance(it.get("answer"), int) or not 0 <= it["answer"] < len(ch):
                        err.append(f"{w} answer 인덱스 범위 밖")
                    else:
                        mcq_pos[it["answer"]] += 1
                    if len(set(ch)) != len(ch):
                        err.append(f"{w} 중복 선택지")
                    if not it.get("explain"):
                        warn.append(f"{w} 해설 없음")
                elif ty == "ox":
                    if not isinstance(it.get("answer"), bool):
                        err.append(f"{w} ox answer는 true/false")
                elif ty == "short":
                    if not it.get("answer"):
                        err.append(f"{w} answer 없음")
                elif ty == "numeric":
                    vs = it.get("vars", {})
                    for name in re.findall(r"\{(\w+)\}", it.get("q", "")):
                        if name not in vs and name != "answer":
                            err.append(f"{w} q의 {{{name}}}가 vars에 없음")
                    try:
                        env = {k: r[0] for k, r in vs.items()}
                        expr = it.get("formula", "").replace("Math.", "__import__('math').")
                        float(eval(expr, {}, env))
                    except Exception as e:
                        err.append(f"{w} formula 계산 실패: {e}")
                elif ty == "essay":
                    if len(it.get("keywords", [])) < 2:
                        err.append(f"{w} 서술형 keywords 2개 이상")
                    if not it.get("model"):
                        err.append(f"{w} 모범답안(model) 없음")
    for k, c in ids.items():
        if c > 1:
            err.append(f"중복 topic id: {k}")

    if a.mindmap_nodes:
        nodes = [l.strip() for l in Path(a.mindmap_nodes).read_text(encoding="utf-8").splitlines() if l.strip()]
        covered = " ".join(
            t.get("name", "") + " " + " ".join(t.get("mindmap_path", []))
            for u in d["units"] for t in u["topics"]
        )
        miss = [n for n in nodes if n not in covered]
        if miss:
            warn.append("마인드맵 노드 중 주제에 안 걸린 것: " + ", ".join(miss))

    if sum(mcq_pos.values()) >= 8:
        top = max(mcq_pos.values()) / sum(mcq_pos.values())
        if top > 0.4:
            warn.append(f"객관식 정답 위치가 한쪽에 몰림 {dict(mcq_pos)}")

    print("문제 유형:", dict(types), "| 난이도:", dict(sorted(diffs.items())), "| 출처:", dict(sources) or "-")
    for w in warn:
        print("WARN", w)
    for e in err:
        print("ERROR", e)
    print("ERROR 0개, 통과" if not err else f"ERROR {len(err)}개")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
