import sys
import time
from collections.abc import Callable
from functools import wraps
from typing import Any

from .storage import StorageError


class AppError(Exception):
    pass


def handle_errors(func: Callable[..., None]) -> Callable[..., int]:
    """오류를 안내 문구로 바꾸고 종료 코드를 돌려준다."""
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> int:
        try:
            func(*args, **kwargs)
            return 0
        except (AppError, StorageError) as e:
            print(f"오류: {e}", file=sys.stderr)
        except (KeyboardInterrupt, EOFError):
            print("\n입력을 취소했어요. 다시 실행해 주세요.", file=sys.stderr)
        except OSError as e:
            print(f"파일 오류: {e}\n힌트: 저장 폴더의 경로와 권한을 확인해 주세요.", file=sys.stderr)
        except Exception as e:
            print(f"예상하지 못한 오류: {e}\n힌트: 저장 파일 형식을 확인해 주세요.", file=sys.stderr)
        return 1
    return wrapper


def log_time(func: Callable[..., None]) -> Callable[..., None]:
    """실행한 명령과 걸린 시간을 기록한다."""
    @wraps(func)
    def wrapper(args: Any) -> None:
        start = time.perf_counter()
        try:
            func(args)
        finally:
            seconds = time.perf_counter() - start
            print(f"[로그] {args.command} 실행 ({seconds:.3f}초)", file=sys.stderr)
    return wrapper
