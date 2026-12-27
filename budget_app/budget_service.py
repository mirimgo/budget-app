import re
from collections import Counter
from pathlib import Path

from .decorators import AppError
from .safety import locked
from .storage import BudgetStore, TransactionRepository


def check_month(text: str) -> str:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", text):
        raise AppError("월은 2026-12 형식으로 입력해 주세요.")
    return text


class BudgetService:
    def __init__(self, data_dir: Path) -> None:
        self.transactions = TransactionRepository(data_dir)
        self.budgets = BudgetStore(data_dir)

    @locked
    def set_budget(self, month: str, amount: int) -> None:
        self.budgets.set(month, amount)

    def report(self, month: str, top: int) -> list[str]:
        income = 0
        expense = 0
        count = 0
        by_category: Counter[str] = Counter()
        for t in self.transactions.stream():
            if not t.date.startswith(month):
                continue
            count += 1
            if t.type == "income":
                income += t.amount
            else:
                expense += t.amount
                by_category[t.category] += t.amount

        lines = [f"[{month} 요약]"]
        if count:
            lines += [
                f"총수입: {income:,}원",
                f"총지출: {expense:,}원",
                f"잔액: {income - expense:,}원",
                f"지출 TOP {top}:",
            ]
            for rank, (name, total) in enumerate(by_category.most_common(top), start=1):
                lines.append(f"  {rank}. {name} {total:,}원")
        else:
            lines.append("데이터 없음")

        budget = self.budgets.load().get(month)
        if budget:
            lines.append(f"예산: {budget:,}원 (사용률 {expense / budget * 100:.1f}%)")
            if expense > budget:
                lines.append(f"⚠️ 경고: 예산을 {expense - budget:,}원 초과했어요!")
        return lines
