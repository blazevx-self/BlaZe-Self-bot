from dataclasses import dataclass
from src.core.enums.status import ResultStatus

@dataclass(frozen=True, slots=True)
class StartResult:
    status: ResultStatus
    text: str