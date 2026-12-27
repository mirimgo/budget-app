import argparse
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .decorators import AppError, handle_errors
from .models import Transaction
from .service import LedgerService, check_amount, check_date, check_type


def ask(label: str, check: Callable[[str], Any]) -> Any:
    """올바른 값이 들어올 때까지 다시 묻는다."""
    while True:
        try:
            return check(input(f"{label}: ").strip())
        except AppError as e:
            print(e)


def build_parser() -> argparse.ArgumentParser:
    help_opt = argparse.ArgumentParser(add_help=False)
    help_opt.add_argument("-h", "-help", "--help", action="help", help="사용법 보기")
    common = argparse.ArgumentParser(add_help=False, parents=[help_opt])
    common.add_argument("-data-dir", "--data-dir", default="data", help="저장 폴더")

    def make(group: Any, name: str, text: str, parent=common) -> argparse.ArgumentParser:
        return group.add_parser(name, help=text, parents=[parent], add_help=False)

    parser = argparse.ArgumentParser(prog="budget_app", parents=[help_opt], add_help=False)
    commands = parser.add_subparsers(dest="command", required=True)

    make(commands, "add", "거래 추가")
    listing = make(commands, "list", "거래 목록")
    listing.add_argument("-limit", "--limit", type=int, default=10, help="출력 개수")

    category = make(commands, "category", "카테고리 관리", help_opt)
    actions = category.add_subparsers(dest="action", required=True)
    make(actions, "list", "목록")
    make(actions, "add", "추가").add_argument("name")
    make(actions, "remove", "삭제").add_argument("name")
    return parser


def show(item: Transaction) -> None:
    tags = ",".join(item.tags)
    print(f"{item.id} | {item.date} | {item.type} | {item.category} | "
          f"{item.amount:,}원 | {item.memo} | {tags}")


@handle_errors
def run(args: argparse.Namespace) -> None:
    service = LedgerService(Path(args.data_dir))

    if args.command == "add":
        item = Transaction(
            date=ask("날짜(YYYY-MM-DD)", check_date),
            type=ask("타입(income/expense)", check_type),
            category=ask("카테고리", service.check_category),
            amount=ask("금액", check_amount),
            memo=input("메모(선택): ").strip(),
            tags=[t.strip() for t in input("태그(선택, 쉼표 구분): ").split(",") if t.strip()],
        )
        service.add(item)
        print(f"저장했어요! id: {item.id}")
    elif args.command == "list":
        if args.limit <= 0:
            raise AppError("--limit은 1 이상이어야 해요.")
        items = service.latest(args.limit)
        for item in items:
            show(item)
        if not items:
            print("거래가 없어요. add로 추가해 보세요.")
    elif args.action == "add":
        service.add_category(args.name)
        print(f"카테고리를 추가했어요: {args.name}")
    elif args.action == "remove":
        service.remove_category(args.name)
        print(f"카테고리를 삭제했어요: {args.name}")
    else:
        print("\n".join(service.categories.load()))


def main() -> int:
    return run(build_parser().parse_args())
