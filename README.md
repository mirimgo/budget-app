# 콘솔 가계부 (budget_app)

수입과 지출을 기록하고 검색, 월별 요약, 예산 경고를 제공하는 콘솔 프로그램입니다.

## 실행 방법
Python 3.10 이상, 표준 라이브러리만 사용합니다.

    python3 -m budget_app <명령> [옵션]
    python3 -m budget_app --help

## 명령 예시

    python3 -m budget_app add
    python3 -m budget_app list --limit 5
    python3 -m budget_app search --from 2026-12-01 --to 2026-12-31 --type expense
    python3 -m budget_app search --category food --q coffee --tag cafe
    python3 -m budget_app update --id <id> --amount 5000
    python3 -m budget_app delete --id <id>
    python3 -m budget_app summary --month 2026-12 --top 3
    python3 -m budget_app budget set --month 2026-12 --amount 300000
    python3 -m budget_app category list
    python3 -m budget_app category add hobby
    python3 -m budget_app category remove hobby
    python3 -m budget_app export --out export.csv --month 2026-12
    python3 -m budget_app import --from export.csv

- 수정(update)은 옵션 방식으로 고정했습니다.
- 사용 중인 카테고리는 삭제할 수 없습니다.
- search는 기본 50건, list는 기본 10건을 출력합니다.

## 저장 파일
기본 위치는 ./data 이며 명령 뒤에 --data-dir 폴더 를 붙여 바꿀 수 있습니다.
형식은 JSONL(한 줄에 JSON 하나), UTF-8 입니다.

| 파일 | 내용 |
|---|---|
| transactions.jsonl | id, type, date, amount, category, memo, tags |
| categories.jsonl | name |
| budgets.jsonl | month, amount |

파일이 없으면 자동 생성하고, 카테고리가 비어 있으면 food, transport, rent, salary, etc 를 만듭니다.

## CSV 스키마 (UTF-8, 헤더 포함)

| column | required | 설명 |
|---|---|---|
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표로 구분 |

가져올 때 한 줄이라도 잘못되면 아무것도 저장하지 않습니다. 같은 파일을 두 번 가져오면 중복 저장됩니다.

## 구조

| 파일 | 역할 |
|---|---|
| cli.py | 명령 입력과 출력 |
| service.py, budget_service.py | 검증, 거래 기능, 요약과 예산 |
| transfer.py | CSV 가져오기와 내보내기 |
| storage.py | 파일 읽기와 쓰기 |
| models.py | 거래 데이터 구조 |
| decorators.py | 예외 처리, 실행 로그와 시간 측정 |

## 설계
- 제너레이터(yield): 거래 파일을 한 줄씩 읽어 큰 파일도 적은 메모리로 처리합니다.
- 데코레이터: 예외 처리와 로그를 기능 코드에서 분리했습니다.
- 타입 힌트: 함수가 받는 값과 돌려주는 값을 드러냅니다.
- 안전한 저장: 수정과 삭제는 임시 파일을 완성한 뒤 원본과 교체합니다.
