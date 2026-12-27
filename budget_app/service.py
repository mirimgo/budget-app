import heapq
import re
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

from .decorators import AppError
from .models import Transaction
from .safety import locked
from .storage import BudgetStore, CategoryStore, TransactionRepository


def check_date(text: str) -> str:
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            raise ValueError
        date.fromisoformat(text)
    except ValueError:
        raise AppError("날짜는 2026-12-27 형식의 실제 날짜여야 해요.")
    return text


def check_type(text: str) -> str:
    if text not in ("income", "expense"):
        raise AppError("타입은 income 또는 expense만 가능해요.")
    return text


def check_amount(text: str) -> int:
    if not text.isdecimal() or int(text) <= 0:
        raise AppError("금액은 1 이상의 숫자로 입력해 주세요. (쉼표 없이)")
    return int(text)


class LedgerService:
    def __init__(self, data_dir: Path) -> None:
        self.transactions = TransactionRepository(data_dir)
        self.categories = CategoryStore(data_dir)
        BudgetStore(data_dir)  # 첫 실행 때 예산 파일도 생성

    def check_category(self, name: str) -> str:
        names = self.categories.load()
        if name not in names:
            raise AppError(
                f"없는 카테고리예요. 사용 가능: {', '.join(names)} (추가: category add 이름)"
            )
        return name

    @locked
    def add(self, item: Transaction) -> None:
        self.transactions.add(item)

    def search(
        self, limit: int, match: Callable[[Transaction], bool] = lambda t: True
    ) -> list[Transaction]:
        """한 건씩 걸러서 최신 limit건만 남긴다."""
        found = (p for p in enumerate(self.transactions.stream()) if match(p[1]))
        top = heapq.nlargest(limit, found, key=lambda p: (p[1].date, p[0]))
        return [item for _, item in top]

    def _find(self, item_id: str) -> Transaction:
        for item in self.transactions.stream():
            if item.id == item_id:
                return item
        raise AppError(f"없는 데이터예요: {item_id} (list로 id를 확인해 주세요)")

    @locked
    def update(self, item_id: str, changes: dict[str, Any]) -> None:
        new_item = replace(self._find(item_id), **changes)
        self.transactions.replace_all(
            new_item if t.id == item_id else t for t in self.transactions.stream()
        )

    @locked
    def delete(self, item_id: str) -> None:
        self._find(item_id)
        self.transactions.replace_all(
            t for t in self.transactions.stream() if t.id != item_id
        )

    @locked
    def add_category(self, name: str) -> None:
        name = name.strip()
        names = self.categories.load()
        if not name or name in names:
            raise AppError("이름이 비었거나 이미 있는 카테고리예요.")
        self.categories.save(names + [name])

    @locked
    def remove_category(self, name: str) -> None:
        names = self.categories.load()
        if name not in names:
            raise AppError("없는 카테고리예요. category list로 확인해 주세요.")
        if any(t.category == name for t in self.transactions.stream()):
            raise AppError("사용 중인 카테고리라 삭제할 수 없어요. 해당 거래를 먼저 수정해 주세요.")
        self.categories.save([n for n in names if n != name])
