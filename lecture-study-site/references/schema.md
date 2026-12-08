# data.json 형식

```json
{
  "id": "ml-2026-2",                 // 진도 저장 키. 과목마다 다르게
  "title": "머신러닝 기말 대비",
  "subtitle": "4·5·6·7·9·10·11주차",
  "admin_code": "4821",              // 잠금 전체 해제 코드
  "units": [
    {
      "name": "4주차 · 평가지표",
      "mindmap": "mindmaps/4.png",   // data.json 기준 상대경로 (선택)
      "topics": [
        {
          "id": "w4-precision",
          "name": "정밀도와 재현율",
          "mindmap_path": ["평가지표", "혼동행렬", "정밀도"],
          "free": false,              // true면 잠금 없이 항상 열림
          "chain": {
            "before": "정확도는 클래스가 불균형하면 99%여도 쓸모없음",
            "tool": "혼동행렬을 쪼개 **양성 예측의 질(정밀도)**과 **놓친 양성(재현율)**을 따로 본다",
            "limit": "둘이 반비례해서 하나만 보면 안 됨 → F1, PR 곡선으로"
          },
          "summary": [
            "정밀도 = TP / (TP + FP): 양성이라 **예측한 것** 중 진짜 양성 비율",
            "재현율 = TP / (TP + FN): **실제 양성** 중 찾아낸 비율",
            "놓치면 큰일(암 진단) → 재현율, 오탐이 비쌈(스팸 필터) → 정밀도"
          ],
          "training_set": [
            {"level": "visible", "text": "정밀도 = TP / (TP + {{FP}})"},
            {"level": "visible", "text": "재현율은 실제 양성 중 {{맞게 찾은|맞춘}} 비율"},
            {"level": "vivid",   "text": "암 진단처럼 놓치면 큰일인 문제는 {{재현율}}을 우선한다"}
          ],
          "figures": [{"src": "pages/week4/p012.jpg", "caption": "혼동행렬 (슬라이드 12)"}],
          "test_set": [ ...아래 유형들... ]
        }
      ]
    }
  ]
}
```

텍스트 안에서 `**굵게**`, `` `코드` `` 를 쓸 수 있다. 수식은 유니코드 평문으로 (σ, Σ, √, ², ≤, →).

## summary 핵심 정리

PDF의 핵심 정리 박스와 사이트의 핵심 정리 카드에 들어간다. 한 줄에 한 개념, 3~6줄. 없으면 PDF는 training_set 문장을 정답을 채운 형태로 대신 쓴다.

## training_set 빈칸

`{{정답}}` 이 입력칸이 된다. 여러 정답은 `{{정답1|정답2}}`. 채점은 공백·대소문자·괄호·따옴표·쉼표를 무시한다.
- `visible`: 정의, 공식, 한 줄 핵심. 이걸 못 채우면 문제를 못 푼다.
- `vivid`: 왜 쓰는지, 언제 쓰는지, 다른 방법과의 차이. 시험의 "이유를 서술하시오"로 이어지는 문장.

## test_set 유형

공통 필드: `q`(문제), `explain`(해설), `difficulty`(1~3), `code`(코드 블록, 선택), `figure`(이미지 경로, 선택), `source`(선택: `"예시문항"` 또는 `"예시 변형"`, 문제 위에 배지로 표시)

```json
{"type":"mcq","q":"다음 중 옳지 **않은** 것은?","choices":["...","...","...","..."],"answer":2,"explain":"...","difficulty":2}
{"type":"mcq","q":"<보기> ㄱ. ... ㄴ. ... ㄷ. ...\n옳은 것을 모두 고르면?","choices":["ㄱ","ㄱ, ㄴ","ㄴ, ㄷ","ㄱ, ㄴ, ㄷ"],"answer":1,"fixed_order":true}
{"type":"ox","q":"정밀도가 높으면 재현율도 항상 높다.","answer":false,"explain":"..."}
{"type":"short","q":"다음 코드의 출력값은?","code":"print([1,2]*2)","answer":["[1, 2, 1, 2]"],"loose":true}
{"type":"numeric","q":"TP={a}, FP={b}일 때 정밀도는? (소수 둘째 자리)","vars":{"a":[20,90],"b":[2,30]},"formula":"a/(a+b)","digits":2,"explain":"{a}/({a}+{b}) = {answer}"}
{"type":"essay","q":"재현율을 우선해야 하는 상황과 그 이유를 서술하시오.","keywords":["놓치|미탐|FN","비용|위험","재현율"],"model":"...","min_hits":2}
```

- `mcq.answer`는 0부터 시작하는 인덱스. 화면에서는 선택지를 섞는다. 보기 조합형처럼 순서가 의미 있으면 `"fixed_order": true`.
- `short.loose: true`면 괄호·따옴표·쉼표·마침표까지 무시하고 채점 (코드 출력값 문제에 사용).
- `numeric.vars`는 `[최소, 최대, 간격]`. 풀 때마다 숫자가 바뀐다. `formula`는 JS 식 (`Math.sqrt`, `Math.log` 가능). `q`/`explain`에 `{변수}`, `{answer}` 치환.
- `essay.keywords`의 각 항목은 `|`로 동의어. `min_hits` 생략 시 60%.
- 오답은 3~6문제 뒤에 다시 나오고, 주제의 모든 문제를 한 번씩 맞혀야 다음 주제가 열린다.
