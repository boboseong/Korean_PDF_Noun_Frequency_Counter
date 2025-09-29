# PDF 명사 빈도 집계기

한국어 PDF 문서에서 명사를 추출하여 문서별·코퍼스 수준의 빈도를 CSV로 저장하는 커맨드라인 도구입니다. `config.yaml`과 CLI 옵션으로 동작을 제어할 수 있으며, 결과물로는 정렬된 빈도표와 파일명 매핑 JSON, 실행 로그가 생성됩니다.

## 주요 기능

- PDFMiner 기반의 텍스트 추출(암호/손상 파일은 스킵)
- NFKC 정규화, 다중 공백 축약, 구두점 제거, 숫자-only 토큰 제외
- MeCab/KhAii/OKT(가능한 경우) 혹은 폴백 토크나이저를 이용한 명사 추출
- 연속된 명사 시퀀스에서 길이 2~3 복합명사를 추가 생성
- 문서별/코퍼스 전체 Counter 및 출현문서수 계산
- `단어 | 빈도 | 출현문서수 | <문서별 빈도>` 스키마의 UTF-8 CSV 출력
- 파일명 컬럼 sanitize 및 `filenames.json` 매핑 저장
- `out/run.log`에 처리 로그 기록

## 설치

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

MeCab/khaiii/OKT 토크나이저는 시스템 환경에 따라 별도의 사전/라이브러리 설치가 필요할 수 있습니다. 설치가 어려운 경우 자동으로 단순 화이트스페이스 토크나이저로 폴백됩니다.

## 실행 예시

```bash
python main.py --config ./config.yaml
```

필요시 CLI 옵션으로 입력 폴더, 출력 경로, 토크나이저 등을 덮어쓸 수 있습니다.

```bash
python main.py --config config.yaml --input ./samples --output ./out/result.csv --tokenizer mecab
```

## 결과물

- `out/word_counts.csv`: 정렬된 명사 빈도표
- `out/filenames.json`: CSV 컬럼명 ↔ 원본 파일명 매핑
- `out/run.log`: 실행 로그 및 경고/에러 기록

## 테스트

일부 유틸리티는 `pytest` 기반 단위 테스트를 포함하고 있습니다. 다음 명령으로 실행할 수 있습니다.

```bash
pytest
```
