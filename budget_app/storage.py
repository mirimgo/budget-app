import json
import os
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from .models import Transaction

DEFAULT_CATEGORIES = ["food", "transport", "rent", "salary", "etc"]


class StorageError(Exception):
    pass


def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """파일을 한 줄씩 읽어서 하나씩 내보낸다 (제너레이터)."""
    with path.open(encoding="utf-8") as f:
        for number, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                raise StorageError(
                    f"{path.name} {number}번째 줄이 손상됐어요. 그 줄을 고치거나 지워 주세요."
                )


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    """임시 파일에 다 쓴 뒤 바꿔치기해서, 중간에 꺼져도 원본이 안전하게 한다."""
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temp, path)


class TransactionRepository:
    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "transactions.jsonl"
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    def stream(self) -> Iterator[Transaction]:
        for row in read_jsonl(self.path):
            yield Transaction.from_dict(row)

    def add(self, item: Transaction) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(item.to_dict(), ensure_ascii=False) + "\n")

    def replace_all(self, items: Iterable[Transaction]) -> None:
        write_jsonl(self.path, (item.to_dict() for item in items))


class CategoryStore:
    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "categories.jsonl"
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
        if not self.load():
            self.save(DEFAULT_CATEGORIES)

    def load(self) -> list[str]:
        return [row["name"] for row in read_jsonl(self.path)]

    def save(self, names: list[str]) -> None:
        write_jsonl(self.path, ({"name": name} for name in names))


class BudgetStore:
    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "budgets.jsonl"
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    def load(self) -> dict[str, int]:
        return {row["month"]: row["amount"] for row in read_jsonl(self.path)}

    def set(self, month: str, amount: int) -> None:
        budgets = self.load()
        budgets[month] = amount
        write_jsonl(self.path, ({"month": m, "amount": a} for m, a in budgets.items()))
