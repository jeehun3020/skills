# lecture-study-site

강의자료 PDF + NotebookLM 마인드맵 → **출력용 학습 PDF**와 **나만의 시험 대비 학습 사이트**를 한 번에 만드는 Claude 스킬.

문제를 만들기 전에 마인드맵 구조를 채팅에서 먼저 보여주고, 교수님 시험 스타일(형식, 꼬는 정도)과 에브리타임 예시문항을 물어본 뒤 그 스타일에 맞춰 출제한다.

- 마인드맵 구조를 따라 주제 순서를 잡고, 주제마다 **흐름 카드**(앞의 문제 → 이 도구 → 남는 한계)
- **training_set**: 개념 빈칸 (visible → vivid)
- **test_set**: 객관식, OX, 단답·코드 출력값, 숫자가 바뀌는 계산 문제, 키워드 채점 서술형
- 오답 재출제, 순차 잠금, 관리자 코드, 진도 저장
- 학습 PDF: 주제별 핵심 정리 → 문제 → 단원 끝 정답과 해설

## 사용법
1. 이 폴더를 Claude 스킬로 추가
2. 강의자료 PDF와 마인드맵 이미지를 올리고 "학습 사이트 만들어줘"

## 구성
```
SKILL.md               작업 순서와 문제 출제 기준
references/schema.md   data.json 형식
scripts/extract.py     PDF → 페이지 텍스트·이미지 (스캔본은 OCR)
scripts/validate.py    문제 데이터 검사, 마인드맵 누락 노드 확인
scripts/build.py       data.json → 학습 사이트 (단일 HTML)
scripts/build_pdf.py   data.json → 학습 PDF (A4)
assets/template.html   학습 사이트 템플릿
```
