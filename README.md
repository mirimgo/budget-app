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
| safety.py | 파일 잠금과 변경 전 백업 |

## 설계
- 제너레이터(yield): 거래 파일을 한 줄씩 읽어 큰 파일도 적은 메모리로 처리합니다.
- 데코레이터: 예외 처리와 로그를 기능 코드에서 분리했습니다.
- 타입 힌트: 함수가 받는 값과 돌려주는 값을 드러냅니다.
- 안전한 저장: 수정과 삭제는 임시 파일을 완성한 뒤 원본과 교체합니다.

## 타입 힌트의 이점
적용 전과 후를 비교하면 다음과 같습니다.

    # 전: 무엇을 넣고 무엇이 나오는지 코드를 읽어야 알 수 있음
    def check_amount(text):

    # 후: 문자열을 받아 정수를 돌려준다는 것이 바로 보임
    def check_amount(text: str) -> int:

input()과 CSV에서 읽은 값은 문자열입니다. check_amount가 int로 바꿔 돌려준다는 것이 서명에 드러나 금액 계산에 문자열을 잘못 쓰는 실수를 줄일 수 있습니다.
편집기의 자동 완성과 타입 검사에도 도움이 됩니다. 다만 파이썬은 실행할 때 타입을 강제하지 않으므로 입력값은 check 함수로 따로 검증합니다.

## 저장 포맷 선택: JSONL과 CSV

| 구분 | JSONL | CSV |
|---|---|---|
| 장점 | 숫자와 목록(tags) 타입 유지, 한 줄 추가와 읽기가 쉬움 | 용량이 작고 엑셀에서 바로 열림 |
| 단점 | 줄마다 필드 이름이 반복되어 용량이 큼 | 모든 값이 문자열이라 변환이 필요하고 목록 표현이 불편함 |

내부 저장에는 amount를 숫자로, tags를 목록으로 그대로 보관할 수 있는 JSONL을 선택했습니다.
CSV는 사람이 표 프로그램으로 편집하거나 다른 곳과 주고받기 좋아 import/export에 사용합니다.

## 거래가 10만 건일 때의 병목과 개선

| 병목 | 이유 | 개선 방안 |
|---|---|---|
| list, search, summary | 매번 파일 전체를 읽음 | 월별로 파일을 나눠 필요한 달만 읽기 |
| summary 반복 실행 | 매번 합계를 다시 계산 | 월별 합계를 캐시하고 거래가 바뀌면 갱신 |
| update, delete | id를 찾으려고 읽은 뒤 전체를 다시 읽고 씀 | 찾기와 쓰기를 한 번에 처리, 월별 파일만 다시 쓰기 |
| id 조회 | 앞에서부터 차례로 비교 | id와 저장 위치를 연결한 인덱스 만들기 |

제너레이터는 메모리 사용을 줄이지만 읽는 시간은 줄이지 않습니다. list와 search는 최신 N건만 메모리에 남깁니다.
위 개선안은 아직 구현하지 않은 계획입니다.

## 클래스별 책임

| 클래스 | 맡는 일 | 맡지 않는 일 |
|---|---|---|
| Transaction | 거래 1건의 데이터와 dict 변환 | 파일 저장 |
| TransactionRepository, CategoryStore, BudgetStore | 각 파일 읽기와 쓰기 | 화면 입출력 |
| LedgerService | 거래 검색·수정·삭제, 카테고리 규칙 | 파일 형식 처리 |
| BudgetService | 월별 합계와 예산 비교 | 명령 해석 |

저장 방식이 바뀌면 저장소 클래스를, 업무 규칙이 바뀌면 서비스 클래스를 중심으로 고치도록 나눴습니다.

## 덮어쓰기 충돌과 백업 방침
- 잠금: 데이터를 바꾸는 동안 data/.lock 파일을 만들고, 끝나면 지웁니다.
- 충돌: 잠금이 있으면 기다리지 않고 안내 후 종료 코드 1로 끝냅니다.
- 백업: 변경 명령을 실행하기 직전의 저장 파일을 data/backup 에 복사합니다. 최근 1회분만 보관합니다.
- 복구: data/backup 의 파일을 data 폴더로 복사합니다.
- 원자적 교체: 수정, 삭제, 가져오기, 카테고리와 예산 저장은 임시 파일을 완성한 뒤 원본과 교체합니다.
- 한계: 강제 종료로 잠금 파일이 남으면 직접 지워야 합니다.

## 공통 기능 분리와 재사용
- handle_errors와 log_time은 모든 명령이 지나가는 run 함수에 적용했습니다. 명령마다 같은 예외 처리와 시간 측정 코드를 반복하지 않기 위해서입니다.
- locked 데코레이터는 데이터를 바꾸는 기능에 적용해 잠금과 백업 코드를 함께 재사용합니다.
- 검증은 값마다 규칙이 달라 데코레이터 대신 함수로 분리했습니다.

| 검증 함수 | 사용하는 곳 |
|---|---|
| check_date | add, update, search, export, import |
| check_type | add, update, search, import |
| check_amount | add, update, import, budget set |
| check_category | add, update, import |
| check_month | summary, export, budget set |

규칙을 한 함수에서 고치면 그 함수를 쓰는 모든 명령에 함께 반영됩니다.
