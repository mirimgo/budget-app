import heapq
import re
from datetime import date
from pathlib import Path

from .decorators import AppError
from .models import Transaction
from .storage import CategoryStore, TransactionRepository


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

    def check_category(self, name: str) -> str:
        names = self.categories.load()
        if name not in names:
            raise AppError(
                f"없는 카테고리예요. 사용 가능: {', '.join(names)} (추가: category add 이름)"
            )
        return name

    def add(self, item: Transaction) -> None:
        self.transactions.add(item)

    def latest(self, limit: int) -> list[Transaction]:
        """전체를 쌓아두지 않고 최신 limit건만 골라낸다."""
        top = heapq.nlargest(
            limit,
            enumerate(self.transactions.stream()),
            key=lambda pair: (pair[1].date, pair[0]),
        )
        return [item for _, item in top]

    def add_category(self, name: str) -> None:
        name = name.strip()
        names = self.categories.load()
        if not name or name in names:
            raise AppError("이름이 비었거나 이미 있는 카테고리예요.")
        self.categories.save(names + [name])

    def remove_category(self, name: str) -> None:
        names = self.categories.load()
        if name not in names:
            raise AppError("없는 카테고리예요. category list로 확인해 주세요.")
        if any(t.category == name for t in self.transactions.stream()):
            raise AppError("사용 중인 카테고리라 삭제할 수 없어요. 해당 거래를 먼저 수정해 주세요.")
        self.categories.save([n for n in names if n != name])
