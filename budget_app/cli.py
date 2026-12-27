import argparse
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .budget_service import BudgetService, check_month
from .decorators import AppError, handle_errors, log_time
from .models import Transaction
from .transfer import export_csv, import_csv
from .service import LedgerService, check_amount, check_date, check_type


def ask(label: str, check: Callable[[str], Any]) -> Any:
    while True:
        try:
            return check(input(f"{label}: ").strip())
        except AppError as e:
            print(e)


def split_tags(text: str) -> list[str]:
    return [t.strip() for t in text.split(",") if t.strip()]


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.exit(2, f"오류: 명령을 이해하지 못했어요. ({message})\n"
                     f"힌트: {self.prog} --help 로 사용법을 확인해 주세요.\n")


def build_parser() -> argparse.ArgumentParser:
    help_opt = argparse.ArgumentParser(add_help=False)
    help_opt.add_argument("-h", "-help", "--help", action="help", help="사용법 보기")
    common = argparse.ArgumentParser(add_help=False, parents=[help_opt])
    common.add_argument("-data-dir", "--data-dir", default="data", help="저장 폴더")

    def make(group: Any, name: str, text: str, parent=common) -> argparse.ArgumentParser:
        return group.add_parser(name, help=text, parents=[parent], add_help=False)

    parser = Parser(prog="budget_app", parents=[help_opt], add_help=False)
    commands = parser.add_subparsers(dest="command", required=True)

    make(commands, "add", "거래 추가")
    listing = make(commands, "list", "거래 목록")
    listing.add_argument("-limit", "--limit", type=int, default=10, help="출력 개수")

    search = make(commands, "search", "거래 검색")
    search.add_argument("-from", "--from", dest="start", help="시작 날짜")
    search.add_argument("-to", "--to", dest="end", help="끝 날짜")
    search.add_argument("-category", "--category")
    search.add_argument("-type", "--type")
    search.add_argument("-q", "--q", help="메모 키워드")
    search.add_argument("-tag", "--tag")
    search.add_argument("-limit", "--limit", type=int, default=50)

    update = make(commands, "update", "거래 수정")
    update.add_argument("-id", "--id", required=True)
    for name in ("date", "type", "category", "amount", "memo", "tags"):
        update.add_argument(f"-{name}", f"--{name}")

    delete = make(commands, "delete", "거래 삭제")
    delete.add_argument("-id", "--id", required=True)

    category = make(commands, "category", "카테고리 관리", help_opt)
    actions = category.add_subparsers(dest="action", required=True)
    make(actions, "list", "목록")
    make(actions, "add", "추가").add_argument("name")
    make(actions, "remove", "삭제").add_argument("name")

    summary = make(commands, "summary", "월별 요약")
    summary.add_argument("-month", "--month", required=True)
    summary.add_argument("-top", "--top", type=int, default=3)

    budget = make(commands, "budget", "예산 관리", help_opt)
    budget_actions = budget.add_subparsers(dest="action", required=True)
    budget_set = make(budget_actions, "set", "예산 설정")
    budget_set.add_argument("-month", "--month", required=True)
    budget_set.add_argument("-amount", "--amount", required=True)

    export = make(commands, "export", "CSV로 내보내기")
    export.add_argument("-out", "--out", required=True)
    export.add_argument("-month", "--month")
    export.add_argument("-from", "--from", dest="start")
    export.add_argument("-to", "--to", dest="end")

    importing = make(commands, "import", "CSV 가져오기")
    importing.add_argument("-from", "--from", dest="source", required=True)
    return parser


def show(items: list[Transaction]) -> None:
    for t in items:
        print(f"{t.id} | {t.date} | {t.type} | {t.category} | "
              f"{t.amount:,}원 | {t.memo} | {','.join(t.tags)}")
    if not items:
        print("해당하는 거래가 없어요.")


def add(service: LedgerService) -> None:
    item = Transaction(
        date=ask("날짜(YYYY-MM-DD)", check_date),
        type=ask("타입(income/expense)", check_type),
        category=ask("카테고리", service.check_category),
        amount=ask("금액", check_amount),
        memo=input("메모(선택): ").strip(),
        tags=split_tags(input("태그(선택, 쉼표 구분): ")),
    )
    service.add(item)
    print(f"저장했어요! id: {item.id}")


def search(service: LedgerService, args: argparse.Namespace) -> None:
    start = check_date(args.start) if args.start else "0000-00-00"
    end = check_date(args.end) if args.end else "9999-99-99"
    if start > end:
        raise AppError("--from이 --to보다 늦어요.")
    if args.type:
        check_type(args.type)

    def match(t: Transaction) -> bool:
        return (start <= t.date <= end
                and (not args.category or t.category == args.category)
                and (not args.type or t.type == args.type)
                and (not args.q or args.q.lower() in t.memo.lower())
                and (not args.tag or args.tag in t.tags))

    show(service.search(args.limit, match))


def update(service: LedgerService, args: argparse.Namespace) -> None:
    checks = {
        "date": check_date,
        "type": check_type,
        "category": service.check_category,
        "amount": check_amount,
        "memo": str,
        "tags": split_tags,
    }
    changes = {
        name: check(getattr(args, name))
        for name, check in checks.items()
        if getattr(args, name) is not None
    }
    if not changes:
        raise AppError("바꿀 항목이 없어요. 예: --amount 5000")
    service.update(args.id, changes)
    print("수정했어요.")


@handle_errors
@log_time
def run(args: argparse.Namespace) -> None:
    service = LedgerService(Path(args.data_dir))

    if args.command in ("list", "search") and args.limit <= 0:
        raise AppError("--limit은 1 이상이어야 해요.")

    if args.command == "add":
        add(service)
    elif args.command == "list":
        show(service.search(args.limit))
    elif args.command == "search":
        search(service, args)
    elif args.command == "update":
        update(service, args)
    elif args.command == "delete":
        service.delete(args.id)
        print("삭제했어요.")
    elif args.command == "summary":
        if args.top <= 0:
            raise AppError("--top은 1 이상이어야 해요.")
        report = BudgetService(Path(args.data_dir)).report(check_month(args.month), args.top)
        print("\n".join(report))
    elif args.command == "budget":
        BudgetService(Path(args.data_dir)).set_budget(
            check_month(args.month), check_amount(args.amount))
        print("예산을 저장했어요.")
    elif args.command == "export":
        if not (args.month or args.start or args.end):
            raise AppError("--month 또는 --from/--to 조건이 필요해요.")
        start = check_date(args.start) if args.start else "0000-00-00"
        end = check_date(args.end) if args.end else "9999-99-99"
        if args.month:
            month = check_month(args.month)
            start, end = max(start, month + "-01"), min(end, month + "-31")
        count = export_csv(service, Path(args.out), start, end)
        print(f"{count}건을 내보냈어요: {args.out}")
    elif args.command == "import":
        count = import_csv(service, Path(args.source))
        print(f"{count}건을 가져왔어요.")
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
