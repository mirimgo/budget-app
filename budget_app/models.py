from dataclasses import asdict, dataclass, field
from typing import Any
from uuid import uuid4


def new_id() -> str:
    return uuid4().hex[:8]


@dataclass
class Transaction:
    type: str          # income 또는 expense
    date: str          # YYYY-MM-DD
    amount: int        # 양수
    category: str
    memo: str = ""
    tags: list[str] = field(default_factory=list)
    id: str = field(default_factory=new_id)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Transaction":
        return cls(**data)
