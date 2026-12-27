import os
import shutil
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from typing import Any

from .storage import StorageError


@contextmanager
def file_lock(data_dir: Path) -> Iterator[None]:
    """잠금 파일이 이미 있으면 다른 실행이 저장 중인 것으로 본다."""
    lock = data_dir / ".lock"
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        raise StorageError(
            f"다른 작업이 저장 중이에요. 잠시 후 다시 해 주세요. (실행 중인 게 없다면 {lock} 삭제)"
        )
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def backup(data_dir: Path) -> None:
    folder = data_dir / "backup"
    folder.mkdir(exist_ok=True)
    for path in data_dir.glob("*.jsonl"):
        shutil.copy2(path, folder / path.name)


def locked(func: Callable[..., Any]) -> Callable[..., Any]:
    """잠그고, 백업한 뒤, 변경한다."""
    @wraps(func)
    def wrapper(owner: Any, *args: Any) -> Any:
        data_dir = owner.transactions.path.parent
        with file_lock(data_dir):
            backup(data_dir)
            return func(owner, *args)
    return wrapper
