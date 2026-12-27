import csv
import os
from itertools import chain
from pathlib import Path

from .decorators import AppError
from .models import Transaction
from .safety import locked
from .service import LedgerService, check_amount, check_date, check_type

FIELDS = ["date", "type", "category", "amount", "memo", "tags"]


def export_csv(service: LedgerService, out: Path, start: str, end: str) -> int:
    if out.suffix.lower() != ".csv":
        raise AppError("저장할 파일 이름은 .csv로 끝나야 해요.")
    temp = out.with_name(out.name + ".tmp")
    count = 0
    with temp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for t in service.transactions.stream():
            if start <= t.date <= end:
                row = {name: getattr(t, name) for name in FIELDS}
                row["tags"] = ",".join(t.tags)
                writer.writerow(row)
                count += 1
    os.replace(temp, out)
    return count


@locked
def import_csv(service: LedgerService, source: Path) -> int:
    if not source.is_file():
        raise AppError(f"파일이 없어요: {source} (경로를 확인해 주세요)")
    items: list[Transaction] = []
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not set(FIELDS[:4]) <= set(reader.fieldnames or []):
            raise AppError("첫 줄에 date,type,category,amount 열 이름이 필요해요.")
        for row in reader:
            value = {name: (row.get(name) or "").strip() for name in FIELDS}
            try:
                items.append(Transaction(
                    date=check_date(value["date"]),
                    type=check_type(value["type"]),
                    category=service.check_category(value["category"]),
                    amount=check_amount(value["amount"]),
                    memo=value["memo"],
                    tags=[x.strip() for x in value["tags"].split(",") if x.strip()],
                ))
            except AppError as e:
                raise AppError(f"CSV {reader.line_num}번째 줄: {e} (아무것도 저장하지 않았어요)")
    service.transactions.replace_all(chain(service.transactions.stream(), items))
    return len(items)
